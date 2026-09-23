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

        # Attempt Real Gemini Multimodal Vision Model
        from backend.agents.ai_service import run_gemini_vision_agent, get_gemini_model_display_name, is_live_ai_available
        real_vision = None
        if is_live_ai_available():
            real_vision = await run_gemini_vision_agent(
                image_path=image_filename,
                expected_item=expected_item,
                image_base64=payload.get("image_base64"),
                mime_type=payload.get("image_mime_type", "image/jpeg")
            )

        if real_vision and "item_name" in real_vision:
            model_name = get_gemini_model_display_name()
            mode_name = "LIVE API"
            detected_item = real_vision.get("item_name", "Apparel")
            damage = real_vision.get("damage", "None")
            confidence = float(real_vision.get("confidence", 0.88))
            summary = real_vision.get("summary", f"{model_name} classified image as '{detected_item}'.")
            extracted_facts = {
                "item_name": detected_item,
                "damage": damage,
                "visual_category": real_vision.get("visual_category", "Apparel"),
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name,
                "anomaly_detected": True if detected_item.lower() != expected_item.lower() else False
            }
        else:
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.42)
            scenario = payload.get("scenario_id", "fraud_mismatch")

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

        return AgentOutput(
            agent_id=self.agent_id,
            agent_name=self.agent_name,
            modality=self.modality,
            extracted_facts=extracted_facts,
            confidence=confidence,
            status="COMPLETED",
            execution_time_ms=0.0,
            summary=summary,
            model=model_name,
            mode=mode_name
        )
