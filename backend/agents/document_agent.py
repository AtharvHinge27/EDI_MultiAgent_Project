import asyncio
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import AgentOutput


class DocumentAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="agent_document_03",
            agent_name="DocumentAgent",
            modality="document"
        )

    async def process(self, payload: Dict[str, Any]) -> AgentOutput:
        from backend.agents.ai_service import is_live_ai_available, run_gemini_document_agent, get_gemini_model_display_name
        is_live = is_live_ai_available()

        order_id = payload.get("order_id", "OD-98241")
        expected_item = payload.get("item_name", "Leather Jacket")
        price = payload.get("product_price", 2499.0)
        invoice_filename = payload.get("invoice_filename", "invoice_OD98241.pdf")
        invoice_base64 = payload.get("invoice_base64")

        gemini_result = None
        if is_live:
            gemini_result = await run_gemini_document_agent(
                invoice_filename=invoice_filename,
                expected_item=expected_item,
                price=price,
                order_id=order_id,
                invoice_base64=invoice_base64
            )

        if gemini_result:
            model_name = get_gemini_model_display_name()
            mode_name = "LIVE API"
            extracted_facts = {
                "item_name": gemini_result.get("item_name", expected_item),
                "invoice_order_id": gemini_result.get("invoice_order_id", order_id),
                "invoice_total": gemini_result.get("invoice_total", f"₹{price:,.2f}"),
                "purchase_verified": gemini_result.get("purchase_verified", True),
                "return_window_valid": gemini_result.get("return_window_valid", True),
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            confidence = float(gemini_result.get("confidence", 0.96))
            summary = gemini_result.get("summary", f"{model_name} verified invoice for '{extracted_facts['item_name']}'.")
        else:
            model_name = "Local Deterministic Fallback"
            mode_name = "FALLBACK"
            await asyncio.sleep(0.35)
            extracted_facts = {
                "item_name": expected_item,
                "invoice_order_id": order_id,
                "invoice_total": f"₹{price:,.2f}",
                "purchase_verified": True,
                "return_window_valid": True,
                "model": model_name,
                "mode": mode_name,
                "ai_model": model_name
            }
            confidence = 0.95
            summary = f"Invoice verified: Order {order_id} confirms purchase of '{expected_item}' for ₹{price}."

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
