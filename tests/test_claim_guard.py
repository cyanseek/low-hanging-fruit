from __future__ import annotations

import json
from pathlib import Path

from low_hanging_fruit.models import AgentOutput, VerificationStatus
from low_hanging_fruit.workflow import _normalize_unbacked_claims


def test_live_host_downgrades_unbacked_strong_status(demo_bundle: Path) -> None:
    output = AgentOutput.model_validate(
        json.loads((demo_bundle / "agent-output.json").read_text(encoding="utf-8"))
    )
    guarded = _normalize_unbacked_claims(output)
    statuses = {item.id: item.current_status for item in guarded.opportunities}
    assert statuses["exact-odd-sum"] is VerificationStatus.SANITY_CHECKED
    assert statuses["damaged-odd-sum"] is VerificationStatus.SANITY_CHECKED
    assert guarded.pilot.startswith("Model-reported pilot")
    assert "downgraded unbacked" in guarded.limitations[-1]
