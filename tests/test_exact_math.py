from __future__ import annotations

import pytest
from pydantic import ValidationError

from low_hanging_fruit.models import Assessment, VerificationStatus
from low_hanging_fruit.verification.exact_math import ExactMathVerifier


def test_exact_math_accepts_valid_certificate() -> None:
    record = ExactMathVerifier().verify(
        {"certificate_type": "sum_first_odds", "n": 10, "claimed_total": 100}, "positive"
    )
    assert record.correctness is Assessment.PASSED
    assert record.status is VerificationStatus.MECHANICALLY_VERIFIED
    assert "exact sum = 100" in record.checks


def test_exact_math_rejects_changed_claim() -> None:
    record = ExactMathVerifier().verify(
        {"certificate_type": "sum_first_odds", "n": 8, "claimed_total": 63}, "negative"
    )
    assert record.correctness is Assessment.FAILED
    assert record.status is VerificationStatus.REJECTED
    assert "exact sum = 64" in record.checks


def test_exact_math_never_accepts_code_payload() -> None:
    with pytest.raises(ValidationError):
        ExactMathVerifier().verify(
            {
                "certificate_type": "sum_first_odds",
                "n": 1,
                "claimed_total": 1,
                "python": "raise SystemExit",
            },
            "untrusted",
        )
