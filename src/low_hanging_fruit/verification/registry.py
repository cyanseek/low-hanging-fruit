"""Explicit verifier registry; no dynamic execution."""

from __future__ import annotations

from low_hanging_fruit.verification.base import Verifier
from low_hanging_fruit.verification.exact_math import ExactMathVerifier


class VerifierRegistry:
    def __init__(self) -> None:
        exact_math = ExactMathVerifier()
        self._verifiers: dict[str, Verifier] = {exact_math.name: exact_math}

    def get(self, name: str) -> Verifier:
        try:
            return self._verifiers[name]
        except KeyError as error:
            raise KeyError(f"unknown verifier: {name}") from error

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._verifiers))
