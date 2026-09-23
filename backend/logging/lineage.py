from typing import List, Dict, Any
from backend.models.schemas import (
    ClaimSubmissionRequest,
    AgentOutput,
    VerificationResult,
    DecisionResult,
    DAGNode,
    DAGEdge,
    LineageGraph
)


class LineageTracker:
    """
    Constructs an inspectable Causal Lineage / Directed Acyclic Graph (DAG)
    representing the end-to-end multi-agent execution pipeline.
    """

    @staticmethod
    def construct_dag(
        request: ClaimSubmissionRequest,
        agents_output: List[AgentOutput],
        verification: VerificationResult,
        decision: DecisionResult
    ) -> LineageGraph:
        nodes: List[DAGNode] = []
        edges: List[DAGEdge] = []

        # 1. Root: Transaction Input
        tx_node_id = f"tx_{request.order_id}"
        nodes.append(
            DAGNode(
                id=tx_node_id,
                label=f"Order {request.order_id}",
                stage="INPUT",
                status="COMPLETED",
                data={
                    "order_id": request.order_id,
                    "item_name": request.item_name,
                    "customer_name": request.customer_name,
                    "product_price": request.product_price,
                    "claim_reason": request.return_reason,
                    "customer_statement": request.customer_description,
                    "evidence_files": [
                        request.image_filename,
                        request.invoice_filename,
                        request.audio_filename
                    ]
                },
                details=f"Customer '{request.customer_name}' initiated {request.request_type} claim for {request.item_name} (₹{request.product_price})."
            )
        )

        # 2. Parallel Agent Nodes
        verifier_node_id = "verifier_stage_05"
        for agent in agents_output:
            agent_node_id = f"node_{agent.agent_id}"
            nodes.append(
                DAGNode(
                    id=agent_node_id,
                    label=f"{agent.agent_name} ({int(agent.confidence * 100)}%)",
                    stage="AGENT_EXECUTION",
                    status="COMPLETED",
                    data={
                        "agent_id": agent.agent_id,
                        "modality": agent.modality,
                        "confidence": agent.confidence,
                        "extracted_facts": agent.extracted_facts,
                        "latency_ms": agent.execution_time_ms,
                        "summary": agent.summary
                    },
                    details=f"Extracted: {agent.extracted_facts.get('item_name')} | Damage: {agent.extracted_facts.get('damage', 'None')} | Latency: {agent.execution_time_ms}ms"
                )
            )

            # Edge: Input -> Agent
            edges.append(
                DAGEdge(
                    from_node=tx_node_id,
                    to_node=agent_node_id,
                    label=f"dispatches {agent.modality}"
                )
            )

            # Edge: Agent -> Cross-Modal Verifier
            edges.append(
                DAGEdge(
                    from_node=agent_node_id,
                    to_node=verifier_node_id,
                    label=f"{agent.modality} JSON output"
                )
            )

        # 3. Verifier Node
        nodes.append(
            DAGNode(
                id=verifier_node_id,
                label="Cross-Modal Verifier (6 Pairs)",
                stage="VERIFICATION",
                status="COMPLETED",
                data={
                    "total_comparisons": verification.total_comparisons,
                    "matches": verification.matches_count,
                    "mismatches": verification.mismatches_count,
                    "pairwise_comparisons": [c.model_dump() for c in verification.comparisons]
                },
                details=f"Evaluated C(4,2) = 6 pairwise combinations: {verification.matches_count} Matches, {verification.mismatches_count} Contradictions detected."
            )
        )

        # 4. Divergence Score Node
        divergence_node_id = "divergence_stage_06"
        nodes.append(
            DAGNode(
                id=divergence_node_id,
                label=f"Divergence Score: {verification.divergence_score:.3f}",
                stage="DIVERGENCE",
                status="COMPLETED",
                data={
                    "divergence_score": verification.divergence_score,
                    "raw_conflict_weight": verification.raw_conflict_weight,
                    "total_potential_weight": verification.total_potential_weight,
                    "formula": "D = Sum(Mismatched c_i * c_j) / Sum(Total c_i * c_j)"
                },
                details=f"Normalized confidence-weighted conflict penalty: {verification.divergence_score}."
            )
        )

        edges.append(
            DAGEdge(
                from_node=verifier_node_id,
                to_node=divergence_node_id,
                label="computes penalty"
            )
        )

        # 5. Decision Engine Node
        decision_node_id = "decision_stage_07"
        nodes.append(
            DAGNode(
                id=decision_node_id,
                label=f"Engine Decision: {decision.decision}",
                stage="DECISION",
                status="COMPLETED",
                data={
                    "decision": decision.decision,
                    "badge_color": decision.decision_badge_color,
                    "thresholds": decision.thresholds,
                    "explanation": decision.explanation,
                    "contradictions": decision.contradictions_detected
                },
                details=f"Policy mapped score {verification.divergence_score} to disposition '{decision.decision}'."
            )
        )

        edges.append(
            DAGEdge(
                from_node=divergence_node_id,
                to_node=decision_node_id,
                label="threshold evaluation"
            )
        )

        return LineageGraph(nodes=nodes, edges=edges)
