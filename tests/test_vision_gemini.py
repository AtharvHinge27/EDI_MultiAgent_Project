import io
import json
import base64
import asyncio
import pytest
from PIL import Image
from unittest.mock import patch, AsyncMock

from backend.models.schemas import ClaimSubmissionRequest
from backend.agents.ai_service import (
    _decode_and_validate_image,
    _parse_json_response,
    run_gemini_vision_agent,
    get_gemini_timeout_seconds,
)
from backend.agents.vision_agent import VisionAgent
from backend.agents.text_agent import TextAgent
from backend.agents.document_agent import DocumentAgent
from backend.agents.audio_agent import AudioAgent
from backend.verifier.cross_modal_verifier import CrossModalVerifier
from backend.decision.decision_engine import DecisionEngine


def _make_test_image_b64(fmt: str = "JPEG", color=(120, 80, 50)) -> str:
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 64), color=color)
    img.save(buf, format=fmt)
    mime = f"image/{fmt.lower()}"
    return f"data:{mime};base64,{base64.b64encode(buf.getvalue()).decode()}"


def test_decode_and_validate_supported_image_formats():
    for fmt, expected_mime in [("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")]:
        b64 = _make_test_image_b64(fmt)
        raw, mime, err = _decode_and_validate_image(b64)
        assert err is None
        assert raw is not None and len(raw) > 0
        assert mime == expected_mime


def test_decode_rejects_unsupported_and_corrupted_images():
    # Unsupported GIF
    gif_b64 = _make_test_image_b64("GIF")
    raw, mime, err = _decode_and_validate_image(gif_b64)
    assert raw is None
    assert err is not None

    # Corrupted base64
    raw, mime, err = _decode_and_validate_image("data:image/jpeg;base64,not_valid_image_bytes!!!")
    assert raw is None
    assert err is not None


def test_parse_json_response_handles_markdown_and_prose():
    wrapped = "Here is the result:\n```json\n{\"item_name\": \"Running Shoes\", \"confidence\": 0.94}\n```"
    parsed = _parse_json_response(wrapped)
    assert parsed["item_name"] == "Running Shoes"
    assert parsed["confidence"] == 0.94


def test_timeout_configuration_defaults_to_30s(monkeypatch):
    monkeypatch.delenv("GEMINI_TIMEOUT_SECONDS", raising=False)
    assert get_gemini_timeout_seconds() == 30.0
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "45")
    assert get_gemini_timeout_seconds() == 45.0


@pytest.mark.asyncio
async def test_1_real_product_mismatch_triggers_verifier_escalation(monkeypatch):
    """TEST 1: Real photograph of shoes when expected product is Leather Jacket."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    shoes_b64 = _make_test_image_b64("JPEG")

    mock_gemini_json = json.dumps({
        "item_name": "Running Shoes",
        "visual_category": "Footwear",
        "damage": "None",
        "damage_location": "None",
        "visible_defects": [],
        "claimed_damage_supported": False,
        "confidence": 0.94,
        "summary": "The uploaded image shows running shoes in intact condition."
    })

    with patch("backend.agents.ai_service._execute_generate_content_detailed", new=AsyncMock(return_value=(mock_gemini_json, None, None))), \
         patch("backend.agents.ai_service.run_gemini_text_agent", new=AsyncMock(return_value=None)), \
         patch("backend.agents.ai_service.run_gemini_document_agent", new=AsyncMock(return_value=None)), \
         patch("backend.agents.ai_service.run_gemini_audio_agent", new=AsyncMock(return_value=None)):

        req = ClaimSubmissionRequest(
            order_id="OD-TEST1",
            item_name="Leather Jacket",
            customer_description="Broken zipper on my leather jacket",
            image_filename="my_shoes.jpg",
            image_base64=shoes_b64,
            image_mime_type="image/jpeg",
            scenario_id="custom_upload",
        )
        payload = req.model_dump()
        agents_out = await asyncio.gather(
            TextAgent().execute(payload),
            VisionAgent().execute(payload),
            DocumentAgent().execute(payload),
            AudioAgent().execute(payload),
        )

        vision_out = next(a for a in agents_out if a.modality == "vision")
        assert vision_out.mode == "LIVE API"
        assert vision_out.extracted_facts["item_name"] == "Running Shoes"
        assert vision_out.extracted_facts["visual_category"] == "Footwear"
        assert vision_out.extracted_facts["anomaly_detected"] is True

        verification = CrossModalVerifier(key_attribute="item_name").verify(agents_out)
        decision = DecisionEngine().evaluate(verification, agents_out)
        assert verification.mismatches_count >= 3
        assert decision.decision == "ESCALATE_TO_HUMAN"


@pytest.mark.asyncio
async def test_2_actual_damage_detection(monkeypatch):
    """TEST 2: Damaged shoes photograph returns structured damage fields."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    b64 = _make_test_image_b64("PNG")

    mock_gemini_json = json.dumps({
        "item_name": "Running Shoes",
        "visual_category": "Footwear",
        "damage": "Torn upper mesh",
        "damage_location": "Front left shoe",
        "visible_defects": ["Torn mesh material"],
        "claimed_damage_supported": True,
        "confidence": 0.94,
        "summary": "The uploaded image shows running shoes with visible damage to the upper mesh."
    })

    with patch("backend.agents.ai_service._execute_generate_content_detailed", new=AsyncMock(return_value=(mock_gemini_json, None, None))):
        res = await run_gemini_vision_agent(
            image_path="damaged_shoes.png",
            expected_item="Running Shoes",
            image_base64=b64,
            mime_type="image/png",
            scenario_id="custom_upload",
        )
        assert res["item_name"] == "Running Shoes"
        assert res["damage"] == "Torn upper mesh"
        assert res["damage_location"] == "Front left shoe"
        assert res["visible_defects"] == ["Torn mesh material"]
        assert res["claimed_damage_supported"] is True


@pytest.mark.asyncio
async def test_3_no_visible_damage_not_invented(monkeypatch):
    """TEST 3: Undamaged product while customer claims damage."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    b64 = _make_test_image_b64("WEBP")

    mock_gemini_json = json.dumps({
        "item_name": "Wrist Watch",
        "visual_category": "Accessories",
        "damage": "None",
        "damage_location": "None",
        "visible_defects": [],
        "claimed_damage_supported": False,
        "confidence": 0.91,
        "summary": "The watch face and strap appear intact with no visible cracks or scratches."
    })

    with patch("backend.agents.ai_service._execute_generate_content_detailed", new=AsyncMock(return_value=(mock_gemini_json, None, None))):
        res = await run_gemini_vision_agent(
            image_path="watch.webp",
            expected_item="Wrist Watch",
            image_base64=b64,
            mime_type="image/webp",
            scenario_id="custom_upload",
            claimed_reason="Cracked glass",
            customer_description="The watch glass is shattered.",
        )
        assert res["damage"] == "None"
        assert res["visible_defects"] == []
        assert res["claimed_damage_supported"] is False


@pytest.mark.asyncio
async def test_4_diverse_product_categories_not_clobbered(monkeypatch):
    """TEST 4: Watch, backpack, mobile phone, and clothing are preserved accurately."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    b64 = _make_test_image_b64("JPEG")

    for product, category in [
        ("Wrist Watch", "Accessories"),
        ("Leather Backpack", "Bags"),
        ("Smartphone", "Electronics"),
        ("Cotton T-Shirt", "Apparel"),
    ]:
        mock_json = json.dumps({
            "item_name": product,
            "visual_category": category,
            "damage": "None",
            "damage_location": "None",
            "visible_defects": [],
            "claimed_damage_supported": False,
            "confidence": 0.9,
            "summary": f"Detected {product}."
        })
        with patch("backend.agents.ai_service._execute_generate_content_detailed", new=AsyncMock(return_value=(mock_json, None, None))):
            res = await run_gemini_vision_agent("item.jpg", product, image_base64=b64, scenario_id="custom_upload")
            assert res["item_name"] == product
            assert res["visual_category"] == category


@pytest.mark.asyncio
async def test_5_fallback_without_api_key(monkeypatch):
    """TEST 5: Running without a Gemini API key uses local deterministic fallback."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr("backend.agents.ai_service.GEMINI_API_KEY", "")

    preset_out = await VisionAgent().execute({
        "item_name": "Leather Jacket",
        "scenario_id": "fraud_mismatch",
        "image_filename": "denim_jeans_evidence.jpg",
    })
    assert preset_out.mode == "FALLBACK"
    assert preset_out.extracted_facts["item_name"] == "Denim Jeans"

    custom_out = await VisionAgent().execute({
        "item_name": "Running Shoes",
        "scenario_id": "custom_upload",
        "image_filename": "shoes.jpg",
        "image_base64": _make_test_image_b64("JPEG"),
    })
    assert custom_out.mode == "FALLBACK"
    assert custom_out.status == "COMPLETED"


@pytest.mark.asyncio
async def test_6_api_failure_and_invalid_upload_do_not_substitute_sample(monkeypatch):
    """TEST 6: Invalid API key / API error / invalid image returns ERROR without substituting denim_jeans.jpg."""
    monkeypatch.setenv("GEMINI_API_KEY", "invalid-key")

    # Missing image in custom_upload
    missing_out = await VisionAgent().execute({
        "item_name": "Running Shoes",
        "scenario_id": "custom_upload",
        "image_filename": "missing.jpg",
        "image_base64": None,
    })
    assert missing_out.status == "ERROR"
    assert missing_out.extracted_facts["item_name"] != "Denim Jeans"
    assert "error" in missing_out.extracted_facts

    # Simulated invalid API key error from Gemini
    with patch(
        "backend.agents.ai_service._execute_generate_content_detailed",
        new=AsyncMock(return_value=(None, "INVALID_API_KEY", "Invalid or unauthorized Gemini API key."))
    ):
        err_out = await VisionAgent().execute({
            "item_name": "Running Shoes",
            "scenario_id": "custom_upload",
            "image_filename": "shoes.jpg",
            "image_base64": _make_test_image_b64("JPEG"),
        })
        assert err_out.status == "ERROR"
        assert err_out.mode == "FALLBACK"
        assert err_out.extracted_facts["error_code"] == "INVALID_API_KEY"
        assert err_out.extracted_facts["item_name"] != "Denim Jeans"
