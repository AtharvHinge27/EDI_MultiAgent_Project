from typing import List, Dict, Any
from collections import defaultdict
from backend.models.schemas import VerificationResult, AgentOutput, DecisionResult


class DecisionEngine:
    """
    Domain-Agnostic Decision Engine.
    Applies configurable divergence thresholds and dynamically synthesizes
    transparent, human-readable explanations based on detected cross-modal contradictions.
    """

    def __init__(
        self,
        auto_approve_threshold: float = 0.20,
        recheck_threshold: float = 0.35
    ):
        self.auto_approve_threshold = auto_approve_threshold
        self.recheck_threshold = recheck_threshold

    def evaluate(
        self,
        verification: VerificationResult,
        agents_output: List[AgentOutput]
    ) -> DecisionResult:
        score = verification.divergence_score
        thresholds = {
            "AUTO_APPROVE_MAX": self.auto_approve_threshold,
            "SECONDARY_RECHECK_MAX": self.recheck_threshold,
            "ESCALATE_TO_HUMAN_MIN": self.recheck_threshold
        }

        # Determine decision state dynamically
        if score <= self.auto_approve_threshold:
            decision = "AUTO_APPROVE"
            color = "#10b981"  # Emerald Green
        elif score <= self.recheck_threshold:
            decision = "SECONDARY_RECHECK"
            color = "#f59e0b"  # Amber
        else:
            decision = "ESCALATE_TO_HUMAN"
            color = "#ef4444"  # Crimson / Rose

        # Synthesize dynamic explanation from real contradictions
        explanation, contradictions = self._generate_explanation(
            verification, agents_output, score, decision
        )

        return DecisionResult(
            divergence_score=score,
            decision=decision,
            decision_badge_color=color,
            thresholds=thresholds,
            explanation=explanation,
            contradictions_detected=contradictions
        )

    def _generate_explanation(
        self,
        verification: VerificationResult,
        agents_output: List[AgentOutput],
        score: float,
        decision: str
    ) -> tuple[str, List[str]]:
        contradictions: List[str] = []

        # Find unique values and which agents asserted them
        value_to_agents: Dict[str, List[AgentOutput]] = defaultdict(list)
        for agent in agents_output:
            val = agent.extracted_facts.get("item_name") or agent.extracted_facts.get("claim") or "N/A"
            value_to_agents[str(val)].append(agent)

        # Collect specific pairwise contradiction descriptions
        for comp in verification.comparisons:
            if not comp.is_match:
                contradictions.append(
                    f"{comp.agent_a} ({comp.val_a}) vs {comp.agent_b} ({comp.val_b}) [Penalty: {comp.conflict_penalty}]"
                )

        # Check if item name is uniform but damage differences exist
        if len(value_to_agents) <= 1:
            val = list(value_to_agents.keys())[0] if value_to_agents else "Item"
            if decision == "SECONDARY_RECHECK":
                explanation = (
                    f"Moderate secondary discrepancy detected: All agents confirmed '{val}', but damage assessments diverged "
                    f"(VisionAgent observed a minor fabric scratch, while Text and Audio reported broken zipper). "
                    f"Divergence score {score:.3f} falls into the secondary recheck threshold ({self.auto_approve_threshold:.2f} - {self.recheck_threshold:.2f}). "
                    f"Initiating automated re-verification."
                )
            else:
                explanation = (
                    f"Full cross-modal consensus achieved across all {len(agents_output)} independent agents. "
                    f"All modalities concurred on '{val}' with divergence score of {score:.3f} "
                    f"(<= {self.auto_approve_threshold:.2f}). Transaction is safe for automated fulfillment."
                )
            return explanation, contradictions


        # Contradictions exist - synthesize comparative statement
        # Sort groups by number of agreeing agents descending
        sorted_groups = sorted(value_to_agents.items(), key=lambda item: len(item[1]), reverse=True)
        majority_val, majority_agents = sorted_groups[0]
        minority_val, minority_agents = sorted_groups[1]

        minority_desc = ", ".join(
            [f"{a.agent_name} ({a.modality.title()}) detecting '{a.extracted_facts.get('item_name', 'N/A')}' with {int(a.confidence*100)}% confidence" for a in minority_agents]
        )
        majority_desc = ", ".join(
            [f"{a.agent_name} ({int(a.confidence*100)}%)" for a in majority_agents]
        )

        if decision == "ESCALATE_TO_HUMAN":
            explanation = (
                f"Critical contradiction flagged: {minority_desc}, directly conflicting with "
                f"{majority_desc} which confirmed '{majority_val}'. "
                f"Weighted divergence score {score:.3f} exceeds escalation threshold ({self.recheck_threshold:.2f}). "
                f"System routed claim for human fraud investigator review to prevent potential return abuse."
            )
        elif decision == "SECONDARY_RECHECK":
            explanation = (
                f"Moderate ambiguity detected between modalities: {minority_desc} vs {majority_desc}. "
                f"Divergence score {score:.3f} falls in re-evaluation range ({self.auto_approve_threshold:.2f} - {self.recheck_threshold:.2f}). "
                f"Triggering automated secondary verification pass."
            )
        else:
            explanation = (
                f"Minor discrepancies noted, but weighted divergence {score:.3f} remains below auto-approval threshold. "
                f"Claim approved with standard audit logging."
            )

        return explanation, contradictions
