"""Deterministic golden evaluation for research decision packages."""

from __future__ import annotations

import json
import shutil
import tempfile
from importlib import resources
from pathlib import Path

from low_hanging_fruit.models import (
    AgentOutput,
    Assessment,
    ExecutionStatus,
    GoldenEvalCheck,
    GoldenEvalReport,
    GoldenSuiteCaseResult,
    GoldenSuiteReport,
    SourceMetadata,
    SourceRecord,
    SourceSnapshot,
    VerificationRecord,
    VerificationStatus,
)
from low_hanging_fruit.runs import read_json, utc_now
from low_hanging_fruit.verification.claims import (
    normalize_unbacked_claims,
    strong_statuses_are_backed,
)
from low_hanging_fruit.verification.evidence import SourceAuditor
from low_hanging_fruit.verification.schema import SchemaVerifier

PROFILE = "research-decision-package-v1"


class GoldenEvaluator:
    """Score only observable contract and evidence properties, never scientific taste."""

    def evaluate(self, run_dir: Path) -> GoldenEvalReport:
        schema_result = SchemaVerifier().validate(run_dir)
        if not schema_result.valid:
            return GoldenEvalReport(
                profile=PROFILE,
                run_dir=str(run_dir),
                evaluated_at=utc_now(),
                score=0,
                passed=False,
                checks=[
                    _check(
                        "bundle-integrity",
                        "The run bundle passes schemas, references, status gates, and hashes.",
                        0,
                        25,
                        False,
                        True,
                        list(schema_result.errors),
                    )
                ],
                limitations=[
                    "Evaluation stopped at the integrity gate; scientific merit was not scored."
                ],
            )

        output = AgentOutput.model_validate(read_json(run_dir / "agent-output.json"))
        records = [
            VerificationRecord.model_validate(item)
            for item in read_json(run_dir / "verification-records.json")
        ]
        snapshots = [
            SourceSnapshot.model_validate(item)
            for item in read_json(run_dir / "source-snapshots.json")
        ]
        checks = [self._integrity_check(), self._opportunity_check(output)]
        checks.append(self._evidence_check(output, snapshots))
        checks.append(self._campaign_check(output))
        checks.append(self._verification_check(output, records))
        checks.append(self._claim_hygiene_check(run_dir, output, records))
        score = round(sum(item.score for item in checks), 2)
        passed = score >= 80 and all(item.passed for item in checks if item.hard_gate)
        return GoldenEvalReport(
            profile=PROFILE,
            run_dir=str(run_dir),
            evaluated_at=utc_now(),
            score=score,
            passed=passed,
            checks=checks,
            limitations=[
                "This deterministic rubric measures package integrity, evidence coverage, and claim "
                "hygiene; it does not measure scientific importance or establish novelty."
            ],
        )

    def _integrity_check(self) -> GoldenEvalCheck:
        return _check(
            "bundle-integrity",
            "The run bundle passes schemas, references, status gates, and hashes.",
            25,
            25,
            True,
            True,
            ["SchemaVerifier returned valid=true"],
        )

    def _opportunity_check(self, output: AgentOutput) -> GoldenEvalCheck:
        complete = sum(
            bool(item.exact_target and item.success_artifact and item.verification_plan)
            for item in output.opportunities
        )
        coverage = complete / len(output.opportunities)
        count_factor = min(1.0, len(output.opportunities) / 3)
        score = round(15 * coverage * count_factor, 2)
        passed = complete == len(output.opportunities) and len(output.opportunities) >= 3
        return _check(
            "opportunity-contract",
            "At least three opportunities expose exact targets, success artifacts, and checks.",
            score,
            15,
            passed,
            False,
            [f"complete cards: {complete}/{len(output.opportunities)}"],
        )

    def _evidence_check(
        self, output: AgentOutput, snapshots: list[SourceSnapshot]
    ) -> GoldenEvalCheck:
        required = {source_id for item in output.opportunities for source_id in item.source_ids}
        covered = {
            item.source_id
            for item in snapshots
            if item.execution_status is ExecutionStatus.COMPLETED or item.trusted_fixture
        }
        missing = sorted(required - covered)
        coverage = len(required & covered) / len(required) if required else 0.0
        score = round(20 * coverage, 2)
        return _check(
            "independent-evidence",
            "Every cited source has an independent bounded snapshot or trusted fixture record.",
            score,
            20,
            bool(required) and not missing,
            True,
            [
                f"covered source locators: {len(required & covered)}/{len(required)}",
                f"missing: {', '.join(missing) if missing else 'none'}",
            ],
        )

    def _campaign_check(self, output: AgentOutput) -> GoldenEvalCheck:
        campaign = output.campaign
        gates = {
            "canonical problem": bool(campaign.canonical_problem.strip()),
            "success contract": bool(campaign.success_contract),
            "non-success variants": bool(campaign.non_success_variants),
            "evidence requirements": bool(campaign.evidence_requirements),
            "verification method": bool(campaign.verification_method),
            "Chinese prompt": len(campaign.prompt_zh_cn.strip()) >= 80,
            "English prompt": len(campaign.prompt_en.strip()) >= 80,
        }
        passed_count = sum(gates.values())
        score = round(15 * passed_count / len(gates), 2)
        return _check(
            "campaign-contract",
            "The bilingual Campaign fixes success, non-success, evidence, and verification terms.",
            score,
            15,
            passed_count == len(gates),
            False,
            [f"{name}: {'pass' if passed else 'fail'}" for name, passed in gates.items()],
        )

    def _verification_check(
        self, output: AgentOutput, records: list[VerificationRecord]
    ) -> GoldenEvalCheck:
        backed, missing = strong_statuses_are_backed(output, records)
        covered = {record.opportunity_id for record in records}
        opportunity_ids = {item.id for item in output.opportunities}
        per_opportunity = opportunity_ids <= covered
        independent = any(record.independent_of_generation for record in records)
        gates = [backed, per_opportunity, independent]
        score = round(15 * sum(gates) / len(gates), 2)
        return _check(
            "verification-integrity",
            "Strong statuses are independently backed and every opportunity has a record.",
            score,
            15,
            all(gates),
            True,
            [
                f"unbacked strong statuses: {', '.join(missing) if missing else 'none'}",
                f"opportunities with records: {len(opportunity_ids & covered)}/{len(opportunity_ids)}",
                f"independent record present: {independent}",
            ],
        )

    def _claim_hygiene_check(
        self,
        run_dir: Path,
        output: AgentOutput,
        records: list[VerificationRecord],
    ) -> GoldenEvalCheck:
        backed, missing = strong_statuses_are_backed(output, records)
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        caveat = "not a calibrated success probability" in report
        limitations = bool(output.limitations)
        gates = [backed, caveat, limitations]
        score = round(10 * sum(gates) / len(gates), 2)
        return _check(
            "claim-hygiene",
            "The report preserves rank caveats, limitations, and conservative claim status.",
            score,
            10,
            all(gates),
            True,
            [
                f"rank caveat present: {caveat}",
                f"limitations present: {limitations}",
                f"unbacked strong statuses: {', '.join(missing) if missing else 'none'}",
            ],
        )


def run_golden_suite() -> GoldenSuiteReport:
    """Execute labelled offline positive and negative controls from the bundled case ledger."""

    from low_hanging_fruit.demo import build_demo

    case_specs = _load_suite_specs()
    results: list[GoldenSuiteCaseResult] = []
    with tempfile.TemporaryDirectory(prefix="lhf-golden-") as temp:
        root = Path(temp)
        baseline = root / "baseline"
        build_demo(baseline, Path.cwd())
        for spec in case_specs:
            scenario = spec["scenario"]
            if scenario == "offline_package_passes":
                report = GoldenEvaluator().evaluate(baseline)
                observed = f"passed={report.passed}, score={report.score:.2f}"
                passed = report.passed
                evidence = [item.id for item in report.checks]
            elif scenario == "tampered_bundle_rejected":
                copied = root / "tampered"
                shutil.copytree(baseline, copied)
                (copied / "report.md").write_text("tampered\n", encoding="utf-8")
                validation = SchemaVerifier().validate(copied)
                observed = f"valid={validation.valid}"
                passed = not validation.valid
                evidence = list(validation.errors)
            elif scenario == "damaged_certificate_rejected":
                records = [
                    VerificationRecord.model_validate(item)
                    for item in read_json(baseline / "verification-records.json")
                ]
                record = next(item for item in records if item.opportunity_id == "damaged-odd-sum")
                observed = f"status={record.status.value}, correctness={record.correctness.value}"
                passed = (
                    record.status is VerificationStatus.REJECTED
                    and record.correctness is Assessment.FAILED
                )
                evidence = record.checks
            elif scenario == "unsafe_source_rejected":
                source = _unsafe_source()
                snapshot = SourceAuditor().audit_one(source)
                observed = (
                    f"status={snapshot.execution_status.value}, safe_url={snapshot.safe_url.value}"
                )
                passed = (
                    snapshot.execution_status is ExecutionStatus.FAILED
                    and snapshot.safe_url is Assessment.FAILED
                )
                evidence = snapshot.errors
            elif scenario == "unbacked_claim_downgraded":
                output = AgentOutput.model_validate(read_json(baseline / "agent-output.json"))
                guarded = normalize_unbacked_claims(output)
                strong = {
                    item.id: item.current_status
                    for item in guarded.opportunities
                    if item.id in {"exact-odd-sum", "damaged-odd-sum"}
                }
                passed = all(
                    status is VerificationStatus.SANITY_CHECKED for status in strong.values()
                )
                observed = ", ".join(
                    f"{key}={value.value}" for key, value in sorted(strong.items())
                )
                evidence = [guarded.limitations[-1]]
            else:
                observed = f"unknown scenario: {scenario}"
                passed = False
                evidence = []
            results.append(
                GoldenSuiteCaseResult(
                    id=spec["id"],
                    expected=spec["expected"],
                    observed=observed,
                    passed=passed,
                    evidence=evidence,
                )
            )
    passed_cases = sum(item.passed for item in results)
    return GoldenSuiteReport(
        suite="golden-suite-v1",
        evaluated_at=utc_now(),
        passed=passed_cases == len(results),
        passed_cases=passed_cases,
        total_cases=len(results),
        cases=results,
    )


def _load_suite_specs() -> list[dict[str, str]]:
    path = resources.files("low_hanging_fruit").joinpath("evals/golden-suite-v1.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [dict(item) for item in payload["cases"]]


def _unsafe_source() -> SourceRecord:
    return SourceRecord(
        id="unsafe-local-file",
        title="Unsafe local file control",
        url="file:///etc/passwd",
        source_type="negative-control",
        authors=[],
        published_at=None,
        retrieved_at=utc_now(),
        primary=False,
        snippet="Negative control for URL policy.",
        identifier="unsafe-local-file",
        supports=[],
        confidence=0,
        content_hash="0" * 64,
        metadata=[SourceMetadata(key="synthetic", value="false")],
    )


def _check(
    id_: str,
    description: str,
    score: float,
    max_score: float,
    passed: bool,
    hard_gate: bool,
    evidence: list[str],
) -> GoldenEvalCheck:
    return GoldenEvalCheck(
        id=id_,
        description=description,
        score=score,
        max_score=max_score,
        passed=passed,
        hard_gate=hard_gate,
        evidence=evidence,
    )
