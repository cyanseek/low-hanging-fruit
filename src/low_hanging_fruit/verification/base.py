"""Verifier protocol."""

from __future__ import annotations

from typing import Any, Protocol

from low_hanging_fruit.models import VerificationRecord


class Verifier(Protocol):
    name: str

    def verify(self, payload: dict[str, Any], opportunity_id: str) -> VerificationRecord: ...
