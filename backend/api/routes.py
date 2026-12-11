import asyncio
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter
from pydantic import BaseModel

from backend.models.schemas import (
    ClaimSubmissionRequest,
    PipelineResponse,
    AgentOutput
)
from backend.agents.text_agent import TextAgent
from backend.agents.vision_agent import VisionAgent
from backend.agents.document_agent import DocumentAgent
from backend.agents.audio_agent import AudioAgent
from backend.verifier.cross_modal_verifier import CrossModalVerifier
from backend.decision.decision_engine import DecisionEngine
from backend.logging.lineage import LineageTracker

router = APIRouter(prefix="/api")


class APIKeyPayload(BaseModel):
    api_key: str


@router.get("/health")
async def health_check():
    from backend.agents.ai_service import is_live_ai_available, get_gemini_model_display_name
    has_live = is_live_ai_available()
    gemini_model = get_gemini_model_display_name()
    return {
        "status": "healthy",
        "architecture": "Domain-Agnostic Multi-Agent Verification Architecture",
        "demonstration_domain": "E-Commerce Return/Exchange Fraud Detection",
        "supported_modalities": ["text", "vision", "document", "audio"],
        "gemini_model": gemini_model,
        "ai_engine": f"{gemini_model} (API Key Configured)" if has_live else "Local Deterministic Fallback",
        "live_ai_active": has_live,
        "mode": "CONFIGURED" if has_live else "FALLBACK"
    }


@router.post("/set-api-key")
async def set_gemini_key(payload: APIKeyPayload):
    from backend.agents.ai_service import set_api_key, is_live_ai_available, get_gemini_model_display_name
    set_api_key(payload.api_key)
    has_live = is_live_ai_available()
    gemini_model = get_gemini_model_display_name()
    return {
        "success": True,
        "live_ai_active": has_live,
        "gemini_model": gemini_model,
        "engine": f"{gemini_model} (API Key Configured)" if has_live else "Local Deterministic Fallback",
        "mode": "CONFIGURED" if has_live else "FALLBACK"
    }


@router.get("/scenarios")
async def get_test_scenarios():
    """
    Provides presets so evaluators and teachers can effortlessly test all three decision outcomes:
    1. Contradictory Fraud (Vision mismatch -> ESCALATE_TO_HUMAN)
    2. Legitimate Return (Full cross-modal consensus -> AUTO_APPROVE)
    3. Borderline Ambiguity (Secondary verification pass -> SECONDARY_RECHECK)
    """
    return [
        {
            "id": "fraud_mismatch",
            "name": "Scenario 1: Cross-Modal Contradiction (Default Fraud Demo)",
            "description": "Customer claims broken zipper on ₹2,499 Leather Jacket. Text, Invoice & Audio agree, but Vision reveals Denim Jeans with no damage.",
            "expected_decision": "ESCALATE_TO_HUMAN",
            "expected_divergence": "> 0.35 (High Conflict)",
            "product": "Leather Jacket",
            "price": 2499,
            "order_id": "OD-98241",
            "reason": "Defective / Broken Zipper",
            "customer_text": "My leather jacket arrived with a completely broken zipper on the front opening.",
            "image_file": "denim_jeans_upload.jpg",
            "invoice_file": "leather_jacket_invoice.pdf",
            "audio_file": "customer_voice_complaint.wav"
        },
        {
            "id": "clean_match",
            "name": "Scenario 2: Cross-Modal Consensus (Legitimate Claim)",
            "description": "All 4 modalities (Text, Image, Invoice, Voice) concur on Leather Jacket with broken zipper.",
            "expected_decision": "AUTO_APPROVE",
            "expected_divergence": "0.00 (Zero Conflict)",
            "product": "Leather Jacket",
            "price": 2499,
            "order_id": "OD-10482",
            "reason": "Defective / Broken Zipper",
            "customer_text": "Broken zipper on the leather jacket purchased last week.",
            "image_file": "jacket_broken_zipper.jpg",
            "invoice_file": "leather_jacket_invoice.pdf",
            "audio_file": "customer_voice_complaint.wav"
        },
        {
            "id": "subtle_discrepancy",
            "name": "Scenario 3: Borderline Ambiguity (Secondary Review)",
            "description": "Item matches Leather Jacket across all modalities, but vision model detects minor fabric scratch rather than broken zipper.",
            "expected_decision": "SECONDARY_RECHECK",
            "expected_divergence": "0.20 - 0.35 (Moderate Discrepancy)",
            "product": "Leather Jacket",
            "price": 2499,
            "order_id": "OD-55912",
            "reason": "Defective / Broken Zipper",
            "customer_text": "The zipper gets stuck and fabric has scratches.",
            "image_file": "jacket_scratch_inspect.jpg",
            "invoice_file": "leather_jacket_invoice.pdf",
            "audio_file": "customer_voice_complaint.wav"
        }
    ]


@router.post("/verify-return", response_model=PipelineResponse)
async def verify_return(claim_input: ClaimSubmissionRequest) -> PipelineResponse:
    """
    Executes the complete multi-agent pipeline:
    1. Ingest input transaction
    2. Parallel execution of 4 independent agents (asyncio.gather)
    3. Receive validated structured JSON outputs
    4. Cross-Modal Verifier runs C(4,2) = 6 pairwise comparisons
    5. Confidence-weighted divergence calculation
    6. Decision Engine applies thresholds & generates dynamic explanation
    7. LineageTracker builds inspectable causal DAG
    """
    payload_dict = claim_input.model_dump()

    # 1. Instantiate domain-agnostic agents
    text_agent = TextAgent()
    vision_agent = VisionAgent()
    doc_agent = DocumentAgent()
    audio_agent = AudioAgent()

    # 2. Parallel execution via asyncio.gather
    agents_output: List[AgentOutput] = await asyncio.gather(
        text_agent.execute(payload_dict),
        vision_agent.execute(payload_dict),
        doc_agent.execute(payload_dict),
        audio_agent.execute(payload_dict)
    )

    # 3. Cross-Modal Verification (C(4, 2) = 6 comparisons)
    verifier = CrossModalVerifier(key_attribute="item_name")
    verification_result = verifier.verify(agents_output)

    # 4. Decision Engine & dynamic explanation
    decision_engine = DecisionEngine(auto_approve_threshold=0.20, recheck_threshold=0.35)
    decision_result = decision_engine.evaluate(verification_result, agents_output)

    # 5. Causal Lineage DAG construction
    dag = LineageTracker.construct_dag(
        request=claim_input,
        agents_output=agents_output,
        verification=verification_result,
        decision=decision_result
    )

    is_live = any(getattr(a, "mode", "") == "LIVE API" for a in agents_output)
    from backend.agents.ai_service import get_gemini_model_display_name
    overall_mode = "LIVE API" if is_live else "FALLBACK"
    overall_model = get_gemini_model_display_name() if is_live else "Local Deterministic Fallback"

    return PipelineResponse(
        transaction_id=f"TX-{claim_input.order_id}-{int(datetime.now().timestamp())}",
        timestamp=datetime.now().isoformat(),
        domain="E-Commerce Return/Exchange (Domain-Agnostic Engine)",
        input_summary=payload_dict,
        agents_output=agents_output,
        verification=verification_result,
        decision=decision_result,
        lineage=dag,
        overall_model=overall_model,
        overall_mode=overall_mode
    )
