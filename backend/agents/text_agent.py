import asyncio
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import AgentOutput


class TextAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="agent_text_01",
            agent_name="TextAgent",
            modality="text"
        )

    async def process(self, payload: Dict[str, Any]) -> AgentOutput:
        # Simulate realistic NLP / LLM extraction latency
        await asyncio.sleep(0.38)

        reason = payload.get("return_reason", "Defective / Broken Zipper")
        description = payload.get("customer_description", "My leather jacket has a broken zipper.")
        requested_item = payload.get("item_name", "Leather Jacket")

        # Attempt Real Gemini NLP Model
        from backend.agents.ai_service import run_gemini_text_agent, get_gemini_model_display_name, is_live_ai_available
        real_result = None
        if is_live_ai_available():
            real_result = await run_gemini_text_agent(description, reason, requested_item)

        input_snapshot = {
            "claimed_item": requested_item,
            "return_reason": reason,
            "customer_description": description,
        }
        trace_info = real_result.get("_trace") if isinstance(real_result, dict) else None

        if real_result and "error" not in real_result and "item_name" in real_result:
            model_name = get_gemini_model_display_name()
            mode_name = "LIVE API"
            extracted_facts = {
                "item_name": real_result.get("item_name", requested_item),
                "damage": real_result.get("damage", "Broken zipper"),
                "claimed_reason": reason,
                "customer_intent": real_result.get("sentiment", "Refund/Return"),
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            confidence = float(real_result.get("confidence", 0.92))
            summary = real_result.get("summary", f"{model_name} identified '{extracted_facts['item_name']}' from claim.")
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Success",
                "error_details": None,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
            }
        else:
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.38)
            extracted_damage = "Broken zipper" if "zipper" in description.lower() or "zipper" in reason.lower() else "General defect"
            confidence = 0.90
            extracted_facts = {
                "item_name": requested_item,
                "damage": extracted_damage,
                "claimed_reason": reason,
                "customer_intent": "Refund/Return",
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            summary = f"Text analysis confirmed customer claim for '{requested_item}' stating damage: '{extracted_damage}'."
            err_detail = (
                trace_info.get("error_details") if trace_info else
                (real_result.get("error") if isinstance(real_result, dict) else "GEMINI_API_KEY not configured; used Local Deterministic Fallback.")
            )
            gemini_trace = {
                "input_data": input_snapshot,
                "prompt": trace_info.get("prompt") if trace_info else None,
                "raw_response": trace_info.get("raw_response") if trace_info else None,
                "api_status": "Fallback",
                "error_details": err_detail,
                "model_used": trace_info.get("model_used") if trace_info else model_name,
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
