from __future__ import annotations

import shutil
from pathlib import Path

from low_hanging_fruit.evaluation import GoldenEvaluator, run_golden_suite
from low_hanging_fruit.models import AgentOutput, Assessment, ExecutionStatus, SourceSnapshot
from low_hanging_fruit.runs import read_json, utc_now
from low_hanging_fruit.verification.evidence import SourceAuditor
from low_hanging_fruit.workflow import finalize_output_package


def test_golden_evaluator_accepts_complete_demo(demo_bundle: Path) -> None:
    report = GoldenEvaluator().evaluate(demo_bundle)
    assert report.passed is True
    assert report.score == 100
    assert {item.id for item in report.checks} == {
        "bundle-integrity",
        "opportunity-contract",
        "independent-evidence",
        "campaign-contract",
        "verification-integrity",
        "claim-hygiene",
    }


def test_golden_evaluator_stops_at_integrity_gate(demo_bundle: Path, tmp_path: Path) -> None:
    copied = tmp_path / "tampered"
    shutil.copytree(demo_bundle, copied)
    (copied / "report.md").write_text("tampered\n", encoding="utf-8")
    report = GoldenEvaluator().evaluate(copied)
    assert report.passed is False
    assert report.score == 0
    assert report.checks[0].hard_gate is True


def test_bundled_golden_suite_passes_all_labelled_controls() -> None:
    report = run_golden_suite()
    assert report.passed is True
    assert report.passed_cases == report.total_cases == 5


def test_missing_independent_source_is_a_hard_gate(demo_bundle: Path, tmp_path: Path) -> None:
    class FailingAuditor:
        def audit(self, sources):  # type: ignore[no-untyped-def]
            snapshots = SourceAuditor().audit(sources)
            snapshots[0] = SourceSnapshot(
                source_id=sources[0].id,
                original_url=sources[0].url,
                final_url=None,
                retrieved_at=utc_now(),
                execution_status=ExecutionStatus.FAILED,
                safe_url=Assessment.FAILED,
                reachable=Assessment.FAILED,
                locator_match=Assessment.UNKNOWN,
                errors=["labelled hard-gate control"],
                conclusion="Controlled source audit failure.",
            )
            return snapshots

    output = AgentOutput.model_validate(read_json(demo_bundle / "agent-output.json"))
    package = finalize_output_package(
        output,
        run_dir=tmp_path / "source-failure",
        workspace=tmp_path,
        source_auditor=FailingAuditor(),  # type: ignore[arg-type]
    )
    evidence = next(item for item in package.evaluation.checks if item.id == "independent-evidence")
    assert evidence.hard_gate is True
    assert evidence.passed is False
    assert package.evaluation.passed is False
