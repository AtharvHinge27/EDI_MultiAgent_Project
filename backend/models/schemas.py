from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ClaimSubmissionRequest(BaseModel):
    order_id: str = Field(default="OD-98241", description="Unique transaction/order identifier")
    item_name: str = Field(default="Leather Jacket", description="Expected or catalog item name")
    product_price: float = Field(default=2499.0, description="Product value in local currency")
    customer_name: str = Field(default="Rahul Sharma", description="Customer full name")
    request_type: str = Field(default="Return", description="Return or Exchange")
    return_reason: str = Field(default="Defective / Broken Zipper", description="Reason selected by user")
    customer_description: str = Field(
        default="My leather jacket arrived with a completely broken zipper on the front opening.",
        description="Customer text statement"
    )
    image_filename: Optional[str] = Field(default="jacket_damage_front.jpg")
    image_base64: Optional[str] = Field(default=None, description="Base64 data of user uploaded image")
    image_mime_type: Optional[str] = Field(default="image/jpeg", description="MIME type of uploaded image")
    invoice_filename: Optional[str] = Field(default="invoice_OD98241.pdf")
    invoice_base64: Optional[str] = Field(default=None, description="Base64 or raw content of invoice")
    audio_filename: Optional[str] = Field(default="customer_voice_claim.wav")
    audio_base64: Optional[str] = Field(default=None, description="Base64 data of voice note")
    scenario_id: Optional[str] = Field(
        default="fraud_mismatch",
        description="Scenario preset to test: 'fraud_mismatch', 'clean_match', 'subtle_discrepancy', 'custom_upload'"
    )


class AgentOutput(BaseModel):
    agent_id: str
    agent_name: str
    modality: str  # "text" | "vision" | "document" | "audio"
    extracted_facts: Dict[str, Any]
    confidence: float
    status: str = "COMPLETED"
    execution_time_ms: float
    summary: str
    model: str = Field(default="Local Deterministic Fallback", description="Actual model name used for inference")
    mode: str = Field(default="FALLBACK", description="Inference mode: 'LIVE API' or 'FALLBACK'")
    gemini_trace: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Actual Gemini API request/response trace for monitoring and inspection"
    )


class PairwiseComparison(BaseModel):
    pair_id: str
    agent_a: str
    agent_b: str
    modality_a: str
    modality_b: str
    attribute_compared: str
    val_a: Any
    val_b: Any
    is_match: bool
    confidence_a: float
    confidence_b: float
    confidence_product: float
    conflict_penalty: float
    notes: str


class VerificationResult(BaseModel):
    total_comparisons: int
    matches_count: int
    mismatches_count: int
    comparisons: List[PairwiseComparison]
    raw_conflict_weight: float
    total_potential_weight: float
    divergence_score: float


class DecisionResult(BaseModel):
    divergence_score: float
    decision: str  # "AUTO_APPROVE" | "SECONDARY_RECHECK" | "ESCALATE_TO_HUMAN"
    decision_badge_color: str
    thresholds: Dict[str, float]
    explanation: str
    contradictions_detected: List[str]


class DAGNode(BaseModel):
    id: str
    label: str
    stage: str
    status: str
    data: Dict[str, Any]
    details: str


class DAGEdge(BaseModel):
    from_node: str
    to_node: str
    label: Optional[str] = None


class LineageGraph(BaseModel):
    nodes: List[DAGNode]
    edges: List[DAGEdge]


class PipelineResponse(BaseModel):
    transaction_id: str
    timestamp: str
    domain: str = "E-Commerce Return/Exchange (Domain-Agnostic Engine)"
    input_summary: Dict[str, Any]
    agents_output: List[AgentOutput]
    verification: VerificationResult
    decision: DecisionResult
    lineage: LineageGraph
    overall_model: Optional[str] = Field(default=None, description="Primary model used across pipeline")
    overall_mode: Optional[str] = Field(default=None, description="Overall execution mode: 'LIVE API' or 'FALLBACK'")
