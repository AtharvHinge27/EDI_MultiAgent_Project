import asyncio
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import AgentOutput


class VisionAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="agent_vision_02",
            agent_name="VisionAgent",
            modality="vision"
        )

    async def process(self, payload: Dict[str, Any]) -> AgentOutput:
        image_filename = payload.get("image_filename", "denim_jeans_evidence.jpg")
        expected_item = payload.get("item_name", "Leather Jacket")
        scenario = payload.get("scenario_id", "fraud_mismatch")
        image_base64 = payload.get("image_base64")
        claimed_reason = payload.get("return_reason", "")
        customer_description = payload.get("customer_description", "")

        # Attempt Real Gemini Multimodal Vision Model
        from backend.agents.ai_service import run_gemini_vision_agent, get_gemini_model_display_name, is_live_ai_available
        real_vision = None
        if is_live_ai_available():
            real_vision = await run_gemini_vision_agent(
                image_path=image_filename,
                expected_item=expected_item,
                image_base64=image_base64,
                mime_type=payload.get("image_mime_type", "image/jpeg"),
                scenario_id=scenario,
                claimed_reason=claimed_reason,
                customer_description=customer_description,
            )

        input_snapshot = {
            "expected_item": expected_item,
            "image_filename": image_filename,
            "image_mime_type": payload.get("image_mime_type", "image/jpeg"),
            "has_uploaded_image": bool(image_base64),
            "scenario_id": scenario,
            "claimed_reason": claimed_reason,
        }
        trace_info = real_vision.get("_trace") if isinstance(real_vision, dict) else None

        agent_status = "COMPLETED"
        if real_vision and "error" not in real_vision and "item_name" in real_vision:
            model_name = get_gemini_model_display_name()
            mode_name = "LIVE API"
            detected_item = real_vision.get("item_name", "Unknown Product")
            damage = real_vision.get("damage", "None")
            confidence = float(real_vision.get("confidence", 0.88))
            summary = real_vision.get("summary", f"{model_name} classified image as '{detected_item}'.")
            extracted_facts = {
                "item_name": detected_item,
                "visual_category": real_vision.get("visual_category", "General Merchandise"),
                "damage": damage,
                "damage_location": real_vision.get("damage_location", "None"),
                "visible_defects": real_vision.get("visible_defects", []),
                "claimed_damage_supported": real_vision.get("claimed_damage_supported", False),
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name,
                "anomaly_detected": detected_item.lower() != expected_item.lower()
            }
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Success",
                "error_details": None,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
                "media_attached": trace_info.get("media_attached") if trace_info else None,
            }
        elif (scenario == "custom_upload" or image_base64 is not None) and real_vision and "error" in real_vision:
            model_name = get_gemini_model_display_name()
            mode_name = "FALLBACK"
            agent_status = "ERROR"
            err_msg = real_vision["error"]
            err_code = real_vision.get("error_code", "VISION_ERROR")
            confidence = 0.0
            summary = f"Vision analysis failed ({err_code}): {err_msg}"
            extracted_facts = {
                "item_name": "Vision Analysis Failed",
                "visual_category": "Unverified",
                "damage": "Unclear",
                "damage_location": "Unclear",
                "visible_defects": [],
                "claimed_damage_supported": False,
                "error": err_msg,
                "error_code": err_code,
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name,
                "anomaly_detected": True
            }
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Failed",
                "error_details": err_msg,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
                "media_attached": trace_info.get("media_attached") if trace_info else None,
            }
        elif scenario == "custom_upload" and not is_live_ai_available():
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.25)
            confidence = 0.50
            summary = (
                f"Custom image '{image_filename}' uploaded, but Gemini API key is not configured. "
                f"Using local deterministic fallback."
            )
            extracted_facts = {
                "item_name": expected_item,
                "visual_category": "Unverified (Fallback)",
                "damage": "Unclear",
                "damage_location": "Unclear",
                "visible_defects": [],
                "claimed_damage_supported": False,
                "fallback_reason": "GEMINI_API_KEY is not configured.",
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name,
                "anomaly_detected": False
            }
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": None,
                "raw_response": None,
                "api_status": "Fallback",
                "error_details": "GEMINI_API_KEY not configured; used Local Deterministic Fallback.",
                "model_used": model_name,
            }
        else:
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.42)

            if scenario == "clean_match":
                item_name = expected_item
                damage = "Broken zipper"
                confidence = 0.92
                summary = "Computer vision detected Leather Jacket with visible broken front zipper."
            elif scenario == "subtle_discrepancy":
                item_name = expected_item
                damage = "Minor fabric scratch"
                confidence = 0.74
                summary = "Computer vision verified Leather Jacket; detected damage differs slightly from claim."
            else:
                item_name = "Denim Jeans"
                damage = "None"
                confidence = 0.85
                summary = "Visual feature analysis classified uploaded image as 'Denim Jeans' with no visible damage."

            extracted_facts = {
                "item_name": item_name,
                "damage": damage,
                "visual_category": "Apparel",
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name,
                "anomaly_detected": True if item_name != expected_item else False
            }
            err_detail = (
                trace_info.get("error_details") if trace_info else
                (real_vision.get("error") if isinstance(real_vision, dict) else "GEMINI_API_KEY not configured; used Local Deterministic Fallback.")
            )
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Fallback",
                "error_details": err_detail,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
                "media_attached": trace_info.get("media_attached") if trace_info else None,
            }

        return AgentOutput(
            agent_id=self.agent_id,
            agent_name=self.agent_name,
            modality=self.modality,
            extracted_facts=extracted_facts,
            confidence=confidence,
            status=agent_status,
            execution_time_ms=0.0,
            summary=summary,
            model=model_name,
            mode=mode_name,
            gemini_trace=gemini_trace
        )
