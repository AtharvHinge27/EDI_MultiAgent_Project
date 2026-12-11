import os
import re
import io
import json
import logging
import base64
import asyncio
from typing import Optional, Dict, Any, Tuple
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
DEFAULT_GEMINI_DISPLAY = os.environ.get("GEMINI_MODEL_DISPLAY", "Gemini 3.5 Flash Lite").strip()
DEFAULT_GEMINI_MODEL_ID = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
SUPPORTED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}
PIL_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def get_gemini_timeout_seconds() -> float:
    """Returns configurable timeout in seconds for Gemini API calls (default 30s)."""
    raw = os.environ.get("GEMINI_TIMEOUT_SECONDS", "30.0").strip()
    try:
        val = float(raw)
        return max(5.0, min(val, 120.0))
    except ValueError:
        return 30.0


def get_api_key() -> str:
    global GEMINI_API_KEY
    return os.environ.get("GEMINI_API_KEY", GEMINI_API_KEY).strip()


def set_api_key(key: str):
    global GEMINI_API_KEY
    GEMINI_API_KEY = key.strip()
    os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY
    # Save to .env while preserving other variables
    env_path = Path(__file__).parent.parent / ".env"
    lines = []
    if env_path.exists():
        lines = [
            line for line in env_path.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("GEMINI_API_KEY=")
        ]
    lines.insert(0, f"GEMINI_API_KEY={GEMINI_API_KEY}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def get_gemini_model_display_name() -> str:
    """Returns the dynamic display name of the Gemini model configured in backend."""
    return os.environ.get("GEMINI_MODEL_DISPLAY", DEFAULT_GEMINI_DISPLAY)


def get_gemini_model_id() -> str:
    """Returns the Gemini API model identifier string."""
    return os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL_ID)


def is_live_ai_available() -> bool:
    return bool(get_api_key())


def get_genai_client():
    key = get_api_key()
    if not key:
        return None
    try:
        from google import genai
        from google.genai import types
        timeout_ms = int(get_gemini_timeout_seconds() * 1000)
        return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=timeout_ms))
    except Exception as e:
        logger.warning(f"Failed to initialize google-genai client: {e}")
        return None


def _clean_json_markdown(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def _parse_json_response(text: str) -> Dict[str, Any]:
    """Parse JSON from Gemini response, tolerating markdown fences or surrounding text."""
    cleaned = _clean_json_markdown(text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", cleaned)
    if match:
        parsed = json.loads(match.group(0))
        if isinstance(parsed, dict):
            return parsed
    raise json.JSONDecodeError("No valid JSON object found in Gemini response", cleaned, 0)


def _classify_gemini_error(exc: Exception) -> Tuple[str, str]:
    """Map Gemini SDK / network exceptions to clear error codes and user-friendly messages."""
    msg = str(exc)
    lower = msg.lower()
    if "api_key_invalid" in lower or "api key not valid" in lower or "invalid api key" in lower or "401" in lower or "403" in lower or "permission_denied" in lower:
        return "INVALID_API_KEY", "Invalid or unauthorized Gemini API key. Check backend/.env or update the key in the UI."
    if "429" in lower or "resource_exhausted" in lower or "quota" in lower or "rate limit" in lower:
        return "RATE_LIMIT", "Gemini API quota exceeded or rate limit reached. Please retry shortly."
    if "timeout" in lower or "timed out" in lower or isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return "TIMEOUT", f"Gemini API request timed out after {get_gemini_timeout_seconds():.0f}s."
    if "503" in lower or "unavailable" in lower or "high demand" in lower:
        return "SERVICE_UNAVAILABLE", "Gemini service is temporarily unavailable due to high demand (503). Please try again shortly."
    return "API_ERROR", f"Gemini service error: {msg}"


async def _execute_generate_content_detailed(client, contents, json_mode: bool = False) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Run generate_content with configurable timeout and return (text, error_code, error_message)."""
    timeout_s = get_gemini_timeout_seconds()
    primary_model = get_gemini_model_id()
    fallback_model = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()

    def _sync_call(model_id: str):
        from google.genai import types
        config = types.GenerateContentConfig(response_mime_type="application/json") if json_mode else None
        resp = client.models.generate_content(
            model=model_id,
            contents=contents,
            config=config,
        )
        if resp and resp.text:
            return resp.text.strip()
        return None

    try:
        text = await asyncio.wait_for(asyncio.to_thread(_sync_call, primary_model), timeout=timeout_s)
        if not text:
            return None, "EMPTY_RESPONSE", "Gemini returned an empty response."
        return text, None, None
    except Exception as exc:
        err_msg_raw = str(exc).lower()
        if ("404" in err_msg_raw or "not_found" in err_msg_raw) and fallback_model and fallback_model != primary_model:
            logger.info(f"Model '{primary_model}' unavailable (404); retrying with fallback model '{fallback_model}'.")
            try:
                text = await asyncio.wait_for(asyncio.to_thread(_sync_call, fallback_model), timeout=timeout_s)
                if not text:
                    return None, "EMPTY_RESPONSE", "Gemini returned an empty response."
                return text, None, None
            except Exception as fallback_exc:
                exc = fallback_exc

        err_code, err_msg = _classify_gemini_error(exc)
        logger.warning(f"Gemini call failed [{err_code}]: {exc}")
        return None, err_code, err_msg


async def _execute_generate_content(client, contents) -> Optional[str]:
    """Helper to run generate_content on configured model with configurable timeout."""
    text, _, _ = await _execute_generate_content_detailed(client, contents, json_mode=True)
    return text


async def run_gemini_text_agent(
    customer_statement: str,
    reason: str,
    claimed_item: str
) -> Optional[Dict[str, Any]]:
    """Executes real Gemini NLP extraction on customer return statement."""
    client = get_genai_client()
    if not client:
        return None

    prompt = f"""
You are a domain-agnostic Text Analysis Agent for a verification system.
Analyze this customer return claim statement:
- Claimed Product: {claimed_item}
- Selected Reason: {reason}
- Customer Statement: "{customer_statement}"

Extract the key facts and return ONLY valid JSON with this exact schema:
{{
  "item_name": "the exact item identified from text (e.g. Leather Jacket)",
  "damage": "specific damage described (e.g. Broken zipper, Torn seam, None)",
  "claimed_reason": "{reason}",
  "sentiment": "Frustrated, Neutral, or Cooperative",
  "confidence": 0.92,
  "summary": "one concise sentence summarizing extracted facts"
}}
"""
    text = None
    try:
        text, err_code, err_msg = await _execute_generate_content_detailed(client, prompt, json_mode=True)
        if err_code or not text:
            return {
                "error": err_msg or "Gemini text analysis failed.",
                "error_code": err_code or "API_ERROR",
                "_trace": {
                    "prompt": prompt.strip(),
                    "raw_response": text,
                    "api_status": "Failed",
                    "error_details": err_msg,
                    "model_used": get_gemini_model_id(),
                },
            }
        parsed = _parse_json_response(text)
        parsed["_trace"] = {
            "prompt": prompt.strip(),
            "raw_response": text,
            "api_status": "Success",
            "error_details": None,
            "model_used": get_gemini_model_id(),
        }
        return parsed
    except Exception as e:
        logger.warning(f"Gemini text agent call failed, falling back to local engine: {e}")
        return {
            "error": str(e),
            "error_code": "INVALID_JSON" if isinstance(e, json.JSONDecodeError) else "API_ERROR",
            "_trace": {
                "prompt": prompt.strip(),
                "raw_response": text,
                "api_status": "Failed",
                "error_details": str(e),
                "model_used": get_gemini_model_id(),
            },
        }


def _decode_and_validate_image(
    image_base64: str,
    fallback_mime: str = "image/jpeg"
) -> Tuple[Optional[bytes], Optional[str], Optional[str]]:
    """
    Decode base64 image data, detect MIME type, and validate that it is a supported image
    (JPEG, JPG, PNG, WEBP). Returns (image_bytes, mime_type, error_message).
    """
    if not image_base64 or not isinstance(image_base64, str):
        return None, None, "No image data was provided."

    declared_mime = (fallback_mime or "image/jpeg").strip().lower()
    if declared_mime == "image/jpg":
        declared_mime = "image/jpeg"

    b64_data = image_base64.strip()
    if "," in b64_data:
        header, b64_data = b64_data.split(",", 1)
        header_lower = header.lower()
        if "image/png" in header_lower:
            declared_mime = "image/png"
        elif "image/webp" in header_lower:
            declared_mime = "image/webp"
        elif "image/jpeg" in header_lower or "image/jpg" in header_lower:
            declared_mime = "image/jpeg"
        elif "image/" in header_lower:
            return None, None, f"Unsupported image format in header: {header}. Supported formats: JPEG, JPG, PNG, WEBP."

    try:
        image_bytes = base64.b64decode(b64_data, validate=True)
    except Exception:
        try:
            image_bytes = base64.b64decode(b64_data)
        except Exception as e:
            return None, None, f"Invalid base64 image encoding: {e}"

    if not image_bytes:
        return None, None, "Uploaded image file is empty."

    try:
        from PIL import Image
        with Image.open(io.BytesIO(image_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
        detected_mime = PIL_FORMAT_TO_MIME.get(img_format)
        if not detected_mime:
            return None, None, f"Unsupported image format '{img_format or 'unknown'}'. Please upload JPEG, JPG, PNG, or WEBP."
        return image_bytes, detected_mime, None
    except Exception as e:
        return None, None, f"Invalid or corrupted image file: {e}"


def _normalize_vision_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize and validate structured JSON returned by Gemini Vision."""
    raw_name = str(data.get("item_name") or "Unknown Product").strip()
    lower_name = raw_name.lower()
    if lower_name in {"denim jeans", "blue jeans", "jeans"}:
        item_name = "Denim Jeans"
    elif lower_name in {"leather jacket", "black leather jacket"}:
        item_name = "Leather Jacket"
    else:
        item_name = raw_name

    visual_category = str(data.get("visual_category") or "General Merchandise").strip()
    damage = str(data.get("damage") or "None").strip()
    damage_location = str(data.get("damage_location") or "None").strip()

    raw_defects = data.get("visible_defects")
    if isinstance(raw_defects, list):
        visible_defects = [str(d).strip() for d in raw_defects if str(d).strip()]
    elif isinstance(raw_defects, str) and raw_defects.strip():
        visible_defects = [raw_defects.strip()]
    else:
        visible_defects = [] if damage.lower() in {"none", "unclear", "n/a", ""} else [damage]

    claimed_supported = data.get("claimed_damage_supported")
    if isinstance(claimed_supported, str):
        claimed_supported = claimed_supported.strip().lower() == "true"
    else:
        claimed_supported = bool(claimed_supported)

    try:
        confidence = float(data.get("confidence", 0.85))
    except (TypeError, ValueError):
        confidence = 0.85
    confidence = round(max(0.0, min(1.0, confidence)), 4)

    summary = str(
        data.get("summary")
        or f"Visual analysis identified '{item_name}' ({visual_category}) with damage status: '{damage}'."
    ).strip()

    return {
        "item_name": item_name,
        "visual_category": visual_category,
        "damage": damage,
        "damage_location": damage_location,
        "visible_defects": visible_defects,
        "claimed_damage_supported": claimed_supported,
        "confidence": confidence,
        "summary": summary,
    }


async def run_gemini_vision_agent(
    image_path: str,
    expected_item: str,
    image_base64: Optional[str] = None,
    mime_type: str = "image/jpeg",
    scenario_id: Optional[str] = None,
    claimed_reason: str = "",
    customer_description: str = "",
) -> Optional[Dict[str, Any]]:
    """
    Executes real Gemini Vision multimodal feature extraction on uploaded image.
    Supports either base64 image data from a browser file picker or preset local sample files.
    Never silently substitutes sample images when scenario_id == 'custom_upload' or image_base64 is given.
    """
    client = get_genai_client()
    if not client:
        return None

    is_custom_upload = scenario_id == "custom_upload" or image_base64 is not None
    image_bytes: Optional[bytes] = None
    resolved_mime = mime_type or "image/jpeg"

    if is_custom_upload:
        if not image_base64:
            return {
                "error": "No uploaded image data received for custom upload.",
                "error_code": "MISSING_IMAGE",
            }
        image_bytes, detected_mime, decode_err = _decode_and_validate_image(image_base64, resolved_mime)
        if decode_err or not image_bytes or not detected_mime:
            return {
                "error": decode_err or "Invalid uploaded image.",
                "error_code": "INVALID_IMAGE",
            }
        resolved_mime = detected_mime
    else:
        resolved_path = Path(image_path)
        if not resolved_path.is_file():
            public_dir = Path(__file__).parent.parent.parent / "frontend" / "public"
            alt_path = public_dir / image_path
            if alt_path.is_file():
                resolved_path = alt_path
            elif scenario_id == "fraud_mismatch":
                resolved_path = public_dir / "denim_jeans.jpg"
            elif scenario_id in ("clean_match", "subtle_discrepancy"):
                resolved_path = public_dir / "leather_jacket.jpg"
            elif "denim" in image_path.lower() or "photo" in image_path.lower():
                resolved_path = public_dir / "denim_jeans.jpg"
            elif "jacket" in image_path.lower() or "proof" in image_path.lower():
                resolved_path = public_dir / "leather_jacket.jpg"
            else:
                resolved_path = public_dir / "denim_jeans.jpg"

        if resolved_path.is_file():
            image_bytes = resolved_path.read_bytes()
            ext = resolved_path.suffix.lower()
            if ext == ".png":
                resolved_mime = "image/png"
            elif ext == ".webp":
                resolved_mime = "image/webp"
            else:
                resolved_mime = "image/jpeg"

    if not image_bytes:
        return {
            "error": f"Image file '{image_path}' could not be loaded.",
            "error_code": "MISSING_IMAGE",
        }

    prompt = f"""
You are a strict, objective Vision Inspection Agent for an e-commerce return verification system.
Inspect the uploaded photograph carefully and independently.

Context from customer's return claim (DO NOT trust blindly—verify visually):
- Expected Product: "{expected_item}"
- Claimed Return Reason: "{claimed_reason or 'Not specified'}"
- Customer Statement: "{customer_description or 'Not specified'}"

Instructions:
1. Identify the ACTUAL product shown in the image (e.g., Running Shoes, Leather Jacket, Denim Jeans, Wrist Watch, Backpack, Smartphone, T-Shirt, etc.). Do NOT guess the expected product if the image shows something else.
2. Identify the broad product category (e.g., Footwear, Apparel, Electronics, Accessories, Bags).
3. Inspect the physical condition strictly based on what is clearly visible in the photograph.
4. List any visible defects or damage. Do NOT invent or assume damage just because the customer claims it.
5. If there is no visible damage, set "damage" to "None", "damage_location" to "None", "visible_defects" to [], and "claimed_damage_supported" to false.
6. If image quality or angle makes damage impossible to confirm, set "damage" to "Unclear" and "claimed_damage_supported" to false.

Return ONLY valid JSON matching this exact schema:
{{
  "item_name": "Running Shoes",
  "visual_category": "Footwear",
  "damage": "Torn upper mesh",
  "damage_location": "Front left shoe",
  "visible_defects": [
    "Torn mesh material"
  ],
  "claimed_damage_supported": true,
  "confidence": 0.94,
  "summary": "The uploaded image shows running shoes with visible damage to the upper mesh."
}}
"""
    text = None
    media_desc = f"{resolved_mime} ({len(image_bytes):,} bytes)"
    try:
        from google.genai import types
        contents = [
            types.Part.from_bytes(data=image_bytes, mime_type=resolved_mime),
            prompt,
        ]
        text, err_code, err_msg = await _execute_generate_content_detailed(client, contents, json_mode=True)
        if err_code or not text:
            return {
                "error": err_msg or "Gemini Vision analysis failed.",
                "error_code": err_code or "API_ERROR",
                "_trace": {
                    "prompt": prompt.strip(),
                    "raw_response": text,
                    "api_status": "Failed",
                    "error_details": err_msg,
                    "model_used": get_gemini_model_id(),
                    "media_attached": media_desc,
                },
            }

        data = _parse_json_response(text)
        normalized = _normalize_vision_payload(data)
        normalized["_trace"] = {
            "prompt": prompt.strip(),
            "raw_response": text,
            "api_status": "Success",
            "error_details": None,
            "model_used": get_gemini_model_id(),
            "media_attached": media_desc,
        }
        return normalized
    except json.JSONDecodeError as e:
        logger.warning(f"Gemini vision returned invalid JSON: {e}")
        return {
            "error": "Gemini Vision returned an invalid JSON response.",
            "error_code": "INVALID_JSON",
            "_trace": {
                "prompt": prompt.strip(),
                "raw_response": text,
                "api_status": "Failed",
                "error_details": str(e),
                "model_used": get_gemini_model_id(),
                "media_attached": media_desc,
            },
        }
    except Exception as e:
        err_code, err_msg = _classify_gemini_error(e)
        logger.warning(f"Gemini vision agent call failed [{err_code}]: {e}")
        return {
            "error": err_msg,
            "error_code": err_code,
            "_trace": {
                "prompt": prompt.strip(),
                "raw_response": text,
                "api_status": "Failed",
                "error_details": err_msg,
                "model_used": get_gemini_model_id(),
                "media_attached": media_desc,
            },
        }


async def run_gemini_document_agent(
    invoice_filename: str,
    expected_item: str,
    price: float = 2499.0,
    order_id: str = "OD-98241",
    invoice_base64: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Executes real Gemini Document reasoning on customer uploaded invoice (PDF, Image, or Doc)."""
    client = get_genai_client()
    if not client:
        return None

    prompt = f"""
You are a Document OCR and Verification Agent for an e-commerce platform.
Analyze this invoice / purchase proof:
- Invoice Filename: {invoice_filename}
- Registered Order ID: {order_id}
- Expected Product: {expected_item}
- Expected Price: ₹{price}

Verify if this document represents a valid purchase for the item, extract the item name and invoice total, and return ONLY valid JSON:
{{
  "item_name": "exact product name identified on invoice (e.g. {expected_item})",
  "invoice_order_id": "{order_id}",
  "invoice_total": "₹{price:,.2f}",
  "purchase_verified": true,
  "return_window_valid": true,
  "confidence": 0.95,
  "summary": "one sentence summarizing document OCR verification"
}}
"""
    text = None
    media_desc = None
    try:
        from google.genai import types

        doc_bytes = None
        mime_type = "application/pdf"

        if invoice_base64:
            if "," in invoice_base64:
                header, b64_data = invoice_base64.split(",", 1)
                if "image/png" in header:
                    mime_type = "image/png"
                elif "image/jpeg" in header or "image/jpg" in header:
                    mime_type = "image/jpeg"
                elif "application/pdf" in header:
                    mime_type = "application/pdf"
            else:
                b64_data = invoice_base64
            try:
                doc_bytes = base64.b64decode(b64_data)
            except Exception as e:
                logger.warning(f"Failed to decode invoice base64: {e}")

        contents = [prompt]
        if doc_bytes and mime_type in ["application/pdf", "image/jpeg", "image/png"]:
            contents.insert(0, types.Part.from_bytes(data=doc_bytes, mime_type=mime_type))
            media_desc = f"{mime_type} ({len(doc_bytes):,} bytes)"

        text, err_code, err_msg = await _execute_generate_content_detailed(client, contents, json_mode=True)
        if err_code or not text:
            return {
                "error": err_msg or "Gemini document analysis failed.",
                "error_code": err_code or "API_ERROR",
                "_trace": {
                    "prompt": prompt.strip(),
                    "raw_response": text,
                    "api_status": "Failed",
                    "error_details": err_msg,
                    "model_used": get_gemini_model_id(),
                    "media_attached": media_desc,
                },
            }

        parsed = _parse_json_response(text)
        parsed["_trace"] = {
            "prompt": prompt.strip(),
            "raw_response": text,
            "api_status": "Success",
            "error_details": None,
            "model_used": get_gemini_model_id(),
            "media_attached": media_desc,
        }
        return parsed
    except Exception as e:
        logger.warning(f"Gemini document agent call failed: {e}")
        return {
            "error": str(e),
            "error_code": "INVALID_JSON" if isinstance(e, json.JSONDecodeError) else "API_ERROR",
            "_trace": {
                "prompt": prompt.strip(),
                "raw_response": text,
                "api_status": "Failed",
                "error_details": str(e),
                "model_used": get_gemini_model_id(),
                "media_attached": media_desc,
            },
        }


async def run_gemini_audio_agent(
    audio_filename: str,
    expected_item: str,
    customer_description: str = "",
    audio_base64: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Executes real Gemini multimodal audio analysis on customer uploaded voice note."""
    client = get_genai_client()
    if not client:
        return None

    prompt = f"""
You are an Audio Speech-to-Text and Voice Authenticity Agent for an e-commerce platform.
Analyze this customer voice return claim:
- Audio Filename: {audio_filename}
- Customer Written Claim: "{customer_description}"
- Claimed Product: {expected_item}

Identify the product discussed, defects mentioned, emotional tone, and authenticity. Return ONLY valid JSON:
{{
  "item_name": "exact product mentioned in audio (e.g. {expected_item})",
  "damage": "defect or issue described (e.g. Broken zipper, Torn fabric, Wrong item)",
  "audio_duration_sec": 4.8,
  "speaker_tone": "Frustrated / Neutral or Calm",
  "voice_authenticity": "Organic Voice",
  "confidence": 0.88,
  "summary": "one concise sentence summarizing audio transcription"
}}
"""
    text = None
    media_desc = None
    try:
        from google.genai import types

        audio_bytes = None
        mime_type = "audio/wav"

        if audio_base64:
            if "," in audio_base64:
                header, b64_data = audio_base64.split(",", 1)
                if "audio/mp3" in header or "audio/mpeg" in header:
                    mime_type = "audio/mp3"
                elif "audio/wav" in header or "audio/x-wav" in header:
                    mime_type = "audio/wav"
                elif "audio/ogg" in header:
                    mime_type = "audio/ogg"
                elif "audio/m4a" in header or "audio/x-m4a" in header or "audio/aac" in header:
                    mime_type = "audio/m4a"
            else:
                b64_data = audio_base64
            try:
                audio_bytes = base64.b64decode(b64_data)
            except Exception as e:
                logger.warning(f"Failed to decode audio base64: {e}")

        contents = [prompt]
        if audio_bytes:
            contents.insert(0, types.Part.from_bytes(data=audio_bytes, mime_type=mime_type))
            media_desc = f"{mime_type} ({len(audio_bytes):,} bytes)"

        text, err_code, err_msg = await _execute_generate_content_detailed(client, contents, json_mode=True)
        if err_code or not text:
            return {
                "error": err_msg or "Gemini audio analysis failed.",
                "error_code": err_code or "API_ERROR",
                "_trace": {
                    "prompt": prompt.strip(),
                    "raw_response": text,
                    "api_status": "Failed",
                    "error_details": err_msg,
                    "model_used": get_gemini_model_id(),
                    "media_attached": media_desc,
                },
            }

        parsed = _parse_json_response(text)
        parsed["_trace"] = {
            "prompt": prompt.strip(),
            "raw_response": text,
            "api_status": "Success",
            "error_details": None,
            "model_used": get_gemini_model_id(),
            "media_attached": media_desc,
        }
        return parsed
    except Exception as e:
        logger.warning(f"Gemini audio agent call failed: {e}")
        return {
            "error": str(e),
            "error_code": "INVALID_JSON" if isinstance(e, json.JSONDecodeError) else "API_ERROR",
            "_trace": {
                "prompt": prompt.strip(),
                "raw_response": text,
                "api_status": "Failed",
                "error_details": str(e),
                "model_used": get_gemini_model_id(),
                "media_attached": media_desc,
            },
        }
