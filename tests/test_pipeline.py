import pytest
import asyncio
from backend.models.schemas import ClaimSubmissionRequest, AgentOutput
from backend.agents.text_agent import TextAgent
from backend.agents.vision_agent import VisionAgent
from backend.agents.document_agent import DocumentAgent
from backend.agents.audio_agent import AudioAgent
from backend.verifier.cross_modal_verifier import CrossModalVerifier
from backend.decision.decision_engine import DecisionEngine
from backend.logging.lineage import LineageTracker


@pytest.mark.asyncio
async def test_parallel_agent_execution():
    request = ClaimSubmissionRequest(
        order_id="OD-98241",
        item_name="Leather Jacket",
        customer_description="Broken zipper",
        scenario_id="fraud_mismatch"
    )
    payload = request.model_dump()

    text_agent = TextAgent()
    vision_agent = VisionAgent()
    doc_agent = DocumentAgent()
    audio_agent = AudioAgent()

    # Verify parallel execution with asyncio.gather
    results = await asyncio.gather(
        text_agent.execute(payload),
        vision_agent.execute(payload),
        doc_agent.execute(payload),
        audio_agent.execute(payload)
    )

    assert len(results) == 4
    agent_names = [a.agent_name for a in results]
    assert "TextAgent" in agent_names
    assert "VisionAgent" in agent_names
    assert "DocumentAgent" in agent_names
    assert "AudioAgent" in agent_names

    # Check confidences & modalities
    text_res = next(a for a in results if a.agent_name == "TextAgent")
    vision_res = next(a for a in results if a.agent_name == "VisionAgent")
    doc_res = next(a for a in results if a.agent_name == "DocumentAgent")
    audio_res = next(a for a in results if a.agent_name == "AudioAgent")

    assert text_res.confidence >= 0.80
    assert text_res.extracted_facts["item_name"] == "Leather Jacket"

    # Vision agent has intentional contradiction
    assert vision_res.confidence >= 0.80
    assert vision_res.extracted_facts["item_name"] == "Denim Jeans"

    assert doc_res.confidence >= 0.80
    assert doc_res.extracted_facts["item_name"] == "Leather Jacket"

    assert audio_res.confidence >= 0.75
    assert audio_res.extracted_facts["item_name"] == "Leather Jacket"



def test_cross_modal_verifier_six_pairwise_comparisons():
    # Construct mock agents output corresponding to prompt specification
    agents = [
        AgentOutput(
            agent_id="1",
            agent_name="TextAgent",
            modality="text",
            extracted_facts={"item_name": "Leather Jacket", "damage": "Broken zipper"},
            confidence=0.90,
            execution_time_ms=380.0,
            summary="Text summary"
        ),
        AgentOutput(
            agent_id="2",
            agent_name="VisionAgent",
            modality="vision",
            extracted_facts={"item_name": "Denim Jeans", "damage": "None"},
            confidence=0.85,
            execution_time_ms=420.0,
            summary="Vision summary"
        ),
        AgentOutput(
            agent_id="3",
            agent_name="DocumentAgent",
            modality="document",
            extracted_facts={"item_name": "Leather Jacket"},
            confidence=0.95,
            execution_time_ms=350.0,
            summary="Doc summary"
        ),
        AgentOutput(
            agent_id="4",
            agent_name="AudioAgent",
            modality="audio",
            extracted_facts={"item_name": "Leather Jacket", "damage": "Broken zipper"},
            confidence=0.80,
            execution_time_ms=400.0,
            summary="Audio summary"
        )
    ]

    verifier = CrossModalVerifier(key_attribute="item_name")
    res = verifier.verify(agents)

    # C(4, 2) MUST equal 6 pairwise comparisons
    assert res.total_comparisons == 6
    assert len(res.comparisons) == 6

    # Verify Text ↔ Vision comparison:
    # Leather Jacket vs Denim Jeans => MISMATCH, 0.90 * 0.85 = 0.765
    tv_comp = next(c for c in res.comparisons if ("Text" in c.pair_id and "Vision" in c.pair_id))
    assert not tv_comp.is_match
    assert tv_comp.val_a == "Leather Jacket"
    assert tv_comp.val_b == "Denim Jeans"
    assert abs(tv_comp.confidence_product - 0.765) < 0.001
    assert abs(tv_comp.conflict_penalty - 0.765) < 0.001

    # Verify Text ↔ Document comparison:
    # Leather Jacket vs Leather Jacket => MATCH, penalty = 0
    td_comp = next(c for c in res.comparisons if ("Text" in c.pair_id and "Document" in c.pair_id))
    assert td_comp.is_match
    assert td_comp.conflict_penalty == 0.0

    # Total mismatches should be exactly 3 (Vision mismatches with Text, Document, and Audio)
    assert res.mismatches_count == 3
    assert res.matches_count == 3

    # Divergence calculation check:
    # Raw conflict = 0.765 + 0.8075 + 0.68 = 2.2525
    # Total potential weight = 0.765 + 0.855 + 0.72 + 0.8075 + 0.68 + 0.76 = 4.5875
    # Divergence = 2.2525 / 4.5875 ~= 0.4910
    assert abs(res.divergence_score - 0.4910) < 0.005


def test_decision_engine_escalate_and_explanation():
    agents = [
        AgentOutput(
            agent_id="1", agent_name="TextAgent", modality="text",
            extracted_facts={"item_name": "Leather Jacket"}, confidence=0.90,
            execution_time_ms=300.0, summary=""
        ),
        AgentOutput(
            agent_id="2", agent_name="VisionAgent", modality="vision",
            extracted_facts={"item_name": "Denim Jeans"}, confidence=0.85,
            execution_time_ms=300.0, summary=""
        ),
        AgentOutput(
            agent_id="3", agent_name="DocumentAgent", modality="document",
            extracted_facts={"item_name": "Leather Jacket"}, confidence=0.95,
            execution_time_ms=300.0, summary=""
        ),
        AgentOutput(
            agent_id="4", agent_name="AudioAgent", modality="audio",
            extracted_facts={"item_name": "Leather Jacket"}, confidence=0.80,
            execution_time_ms=300.0, summary=""
        )
    ]

    verifier = CrossModalVerifier(key_attribute="item_name")
    v_res = verifier.verify(agents)

    engine = DecisionEngine(auto_approve_threshold=0.20, recheck_threshold=0.35)
    decision_res = engine.evaluate(v_res, agents)

    # Divergence > 0.35 => ESCALATE_TO_HUMAN
    assert decision_res.decision == "ESCALATE_TO_HUMAN"
    assert "VisionAgent" in decision_res.explanation
    assert "Denim Jeans" in decision_res.explanation
    assert "Leather Jacket" in decision_res.explanation


def test_lineage_graph_dag_structure():
    req = ClaimSubmissionRequest()
    agents = [
        AgentOutput(
            agent_id="1", agent_name="TextAgent", modality="text",
            extracted_facts={"item_name": "Leather Jacket"}, confidence=0.90,
            execution_time_ms=300.0, summary=""
        )
    ]
    verifier = CrossModalVerifier()
    v_res = verifier.verify(agents)
    engine = DecisionEngine()
    d_res = engine.evaluate(v_res, agents)

    dag = LineageTracker.construct_dag(req, agents, v_res, d_res)
    assert len(dag.nodes) >= 4
    assert any(n.stage == "INPUT" for n in dag.nodes)
    assert any(n.stage == "VERIFICATION" for n in dag.nodes)
    assert any(n.stage == "DECISION" for n in dag.nodes)
