"""Deterministic LHF Rank calculation."""

from __future__ import annotations

from dataclasses import dataclass

from low_hanging_fruit.models import OpportunityCard, ScoreBreakdown


@dataclass(frozen=True, slots=True)
class ScoreWeights:
    impact: float = 0.30
    ai_fit: float = 0.25
    verifiability: float = 0.25
    timing: float = 0.10
    understandability: float = 0.10

    def normalized(self) -> dict[str, float]:
        values = {
            "impact": self.impact,
            "ai_fit": self.ai_fit,
            "verifiability": self.verifiability,
            "timing": self.timing,
            "understandability": self.understandability,
        }
        if any(value < 0 for value in values.values()):
            raise ValueError("score weights cannot be negative")
        total = sum(values.values())
        if total <= 0:
            raise ValueError("at least one score weight must be positive")
        return {key: value / total for key, value in values.items()}


DEFAULT_WEIGHTS = ScoreWeights()


def calculate_lhf_rank(breakdown: ScoreBreakdown, weights: ScoreWeights = DEFAULT_WEIGHTS) -> float:
    normalized = weights.normalized()
    score = breakdown.impact * normalized["impact"]
    score += breakdown.ai_fit * normalized["ai_fit"]
    score += breakdown.verifiability * normalized["verifiability"]
    score += breakdown.timing * normalized["timing"]
    score += breakdown.understandability * normalized["understandability"]
    return round(score, 2)


def rescore_opportunity(
    opportunity: OpportunityCard, weights: ScoreWeights = DEFAULT_WEIGHTS
) -> OpportunityCard:
    breakdown = ScoreBreakdown(
        impact=opportunity.impact,
        ai_fit=opportunity.ai_fit,
        verifiability=opportunity.verifiability,
        timing=opportunity.timing,
        understandability=opportunity.understandability,
    )
    return opportunity.model_copy(
        update={"score_breakdown": breakdown, "lhf_rank": calculate_lhf_rank(breakdown, weights)}
    )
