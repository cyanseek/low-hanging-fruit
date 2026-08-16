"""Exact arithmetic verifier with an auditable positive and negative control."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sympy import Integer

from low_hanging_fruit.models import (
    Assessment,
    ExecutionStatus,
    VerificationRecord,
    VerificationStatus,
)
from low_hanging_fruit.runs import sha256_bytes, stable_json_bytes, utc_now


class SumFirstOddsCertificate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    certificate_type: str = Field(pattern=r"^sum_first_odds$")
    n: int = Field(gt=0, le=100_000)
    claimed_total: int


class ExactMathVerifier:
    name = "exact-math/sum-first-odds-v1"

    def verify(self, payload: dict[str, Any], opportunity_id: str) -> VerificationRecord:
        certificate = SumFirstOddsCertificate.model_validate(payload)
        exact_sum = sum(Integer(2 * index + 1) for index in range(certificate.n))
        expected = Integer(certificate.n) ** 2
        passed = exact_sum == expected == Integer(certificate.claimed_total)
        checks = [
            f"summed {certificate.n} exact integer terms",
            f"exact sum = {exact_sum}",
            f"n^2 = {expected}",
            f"claimed total = {certificate.claimed_total}",
        ]
        conclusion = (
            "Exact integer identity and claimed total agree."
            if passed
            else "Rejected: the claimed total does not match the exact integer identity."
        )
        output = {"passed": passed, "checks": checks, "conclusion": conclusion}
        return VerificationRecord(
            id=f"verify-{opportunity_id}",
            opportunity_id=opportunity_id,
            correctness=Assessment.PASSED if passed else Assessment.FAILED,
            statement_match=Assessment.PASSED,
            novelty=Assessment.NOT_APPLICABLE,
            verifier=self.name,
            input_hash=sha256_bytes(stable_json_bytes(payload)),
            output_hash=sha256_bytes(stable_json_bytes(output)),
            execution_status=ExecutionStatus.COMPLETED,
            status=(
                VerificationStatus.MECHANICALLY_VERIFIED if passed else VerificationStatus.REJECTED
            ),
            conclusion=conclusion,
            checks=checks,
            limitations=[
                "This verifier checks only the stated finite integer certificate, not research novelty."
            ],
            verified_at=utc_now(),
            independent_of_generation=True,
        )
