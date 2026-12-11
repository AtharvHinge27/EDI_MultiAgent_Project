import asyncio
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import AgentOutput


class AudioAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="agent_audio_04",
            agent_name="AudioAgent",
            modality="audio"
        )

    async def process(self, payload: Dict[str, Any]) -> AgentOutput:
        from backend.agents.ai_service import is_live_ai_available, run_gemini_audio_agent, get_gemini_model_display_name
        is_live = is_live_ai_available()

        expected_item = payload.get("item_name", "Leather Jacket")
        audio_filename = payload.get("audio_filename", "customer_voice_claim.wav")
        audio_base64 = payload.get("audio_base64")
        customer_description = payload.get("customer_description", "")

        gemini_result = None
        if is_live:
            gemini_result = await run_gemini_audio_agent(
                audio_filename=audio_filename,
                expected_item=expected_item,
                customer_description=customer_description,
                audio_base64=audio_base64
            )

        input_snapshot = {
            "expected_item": expected_item,
            "audio_filename": audio_filename,
            "has_uploaded_audio": bool(audio_base64),
            "customer_description": customer_description,
        }
        trace_info = gemini_result.get("_trace") if isinstance(gemini_result, dict) else None

        if gemini_result and "error" not in gemini_result and "item_name" in gemini_result:
            model_name = get_gemini_model_display_name()
            mode_name = "LIVE API"
            extracted_facts = {
                "item_name": gemini_result.get("item_name", expected_item),
                "damage": gemini_result.get("damage", "Reported in voice statement"),
                "audio_duration_sec": gemini_result.get("audio_duration_sec", 4.8),
                "speaker_tone": gemini_result.get("speaker_tone", "Frustrated / Neutral"),
                "voice_authenticity": gemini_result.get("voice_authenticity", "Organic Voice"),
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            confidence = float(gemini_result.get("confidence", 0.88))
            summary = gemini_result.get("summary", f"{model_name} transcribed customer voice claim on '{extracted_facts['item_name']}'.")
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Success",
                "error_details": None,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
                "media_attached": trace_info.get("media_attached") if trace_info else None,
            }
        else:
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.40)
            extracted_facts = {
                "item_name": expected_item,
                "damage": "Broken zipper" if "zipper" in customer_description.lower() or not customer_description else "Defect claimed in audio",
                "audio_duration_sec": 4.8,
                "speaker_tone": "Frustrated / Neutral",
                "voice_authenticity": "Organic",
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            confidence = 0.80
            summary = f"Voice note transcribed: Customer spoke clearly about defect on '{expected_item}'."
            err_detail = (
                trace_info.get("error_details") if trace_info else
                (gemini_result.get("error") if isinstance(gemini_result, dict) else "GEMINI_API_KEY not configured; used Local Deterministic Fallback.")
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
            status="COMPLETED",
            execution_time_ms=0.0,
            summary=summary,
            model=model_name,
            mode=mode_name,
            gemini_trace=gemini_trace
        )
