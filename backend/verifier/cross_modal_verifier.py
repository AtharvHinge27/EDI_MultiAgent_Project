import itertools
from typing import List, Dict, Any, Tuple
from backend.models.schemas import AgentOutput, PairwiseComparison, VerificationResult


class CrossModalVerifier:
    """
    Domain-Agnostic Cross-Modal Verification Engine.
    Receives N independent agent outputs and computes all C(N, 2) pairwise comparisons.
    Calculates alignment, confidence-weighted conflict penalties, and overall divergence.
    """

    def __init__(self, key_attribute: str = "item_name"):
        self.key_attribute = key_attribute

    def verify(self, agents_output: List[AgentOutput]) -> VerificationResult:
        comparisons: List[PairwiseComparison] = []
        raw_conflict_weight = 0.0
        total_potential_weight = 0.0
        matches_count = 0
        mismatches_count = 0

        # Generate all pairwise combinations: C(N, 2)
        pairs: List[Tuple[AgentOutput, AgentOutput]] = list(itertools.combinations(agents_output, 2))

        for agent_a, agent_b in pairs:
            # Extract common fact to compare (generic domain-agnostic attribute extraction)
            val_a = agent_a.extracted_facts.get(self.key_attribute) or agent_a.extracted_facts.get("claim") or "N/A"
            val_b = agent_b.extracted_facts.get(self.key_attribute) or agent_b.extracted_facts.get("claim") or "N/A"

            # Primary attribute match
            primary_match = str(val_a).strip().lower() == str(val_b).strip().lower()

            # Secondary attribute check (e.g. damage) if available
            damage_a = agent_a.extracted_facts.get("damage")
            damage_b = agent_b.extracted_facts.get("damage")
            damage_match = True
            if damage_a and damage_b:
                damage_match = str(damage_a).strip().lower() == str(damage_b).strip().lower()

            is_match = primary_match and damage_match

            # Confidence-weighted product
            c_a = agent_a.confidence
            c_b = agent_b.confidence
            conf_product = round(c_a * c_b, 4)
            total_potential_weight += conf_product

            if primary_match and damage_match:
                matches_count += 1
                penalty = 0.0
                notes = f"Consensus achieved: both agents confirmed '{val_a}'."
            elif not primary_match:
                # Severe primary mismatch (e.g. Denim Jeans vs Leather Jacket)
                mismatches_count += 1
                penalty = conf_product
                raw_conflict_weight += penalty
                notes = f"CONTRADICTION: {agent_a.agent_name} ({agent_a.modality}) identified '{val_a}', but {agent_b.agent_name} ({agent_b.modality}) identified '{val_b}'."
            else:
                # Moderate secondary discrepancy (e.g. Broken zipper vs Minor fabric scratch)
                mismatches_count += 1
                penalty = round(0.90 * conf_product, 4)
                raw_conflict_weight += penalty
                notes = f"SECONDARY DISCREPANCY: Item matched ('{val_a}'), but damage diverged ('{damage_a}' vs '{damage_b}')."


            pair_label = f"{agent_a.agent_name} ({agent_a.modality.title()}) ↔ {agent_b.agent_name} ({agent_b.modality.title()})"

            comparisons.append(
                PairwiseComparison(
                    pair_id=pair_label,
                    agent_a=agent_a.agent_name,
                    agent_b=agent_b.agent_name,
                    modality_a=agent_a.modality,
                    modality_b=agent_b.modality,
                    attribute_compared=self.key_attribute,
                    val_a=val_a,
                    val_b=val_b,
                    is_match=is_match,
                    confidence_a=c_a,
                    confidence_b=c_b,
                    confidence_product=conf_product,
                    conflict_penalty=round(penalty, 4),
                    notes=notes
                )
            )

        # Calculate normalized divergence score: [0.0, 1.0]
        if total_potential_weight > 0:
            divergence_score = round(raw_conflict_weight / total_potential_weight, 4)
        else:
            divergence_score = 0.0

        return VerificationResult(
            total_comparisons=len(comparisons),
            matches_count=matches_count,
            mismatches_count=mismatches_count,
            comparisons=comparisons,
            raw_conflict_weight=round(raw_conflict_weight, 4),
            total_potential_weight=round(total_potential_weight, 4),
            divergence_score=divergence_score
        )
