from __future__ import annotations

import pytest
from pydantic import ValidationError

from low_hanging_fruit.assessment.scoring import ScoreWeights, calculate_lhf_rank
from low_hanging_fruit.models import ScoreBreakdown


def test_default_lhf_rank_is_deterministic() -> None:
    breakdown = ScoreBreakdown(
        impact=80, ai_fit=70, verifiability=90, timing=60, understandability=50
    )
    assert calculate_lhf_rank(breakdown) == 75.0


def test_custom_weights_are_normalized() -> None:
    breakdown = ScoreBreakdown(impact=100, ai_fit=0, verifiability=0, timing=0, understandability=0)
    weights = ScoreWeights(impact=2, ai_fit=0, verifiability=0, timing=0, understandability=0)
    assert calculate_lhf_rank(breakdown, weights) == 100


def test_invalid_score_and_weights_fail_closed() -> None:
    with pytest.raises(ValidationError):
        ScoreBreakdown(impact=101, ai_fit=0, verifiability=0, timing=0, understandability=0)
    with pytest.raises(ValueError, match="cannot be negative"):
        ScoreWeights(impact=-1).normalized()
    with pytest.raises(ValueError, match="at least one"):
        ScoreWeights(0, 0, 0, 0, 0).normalized()
