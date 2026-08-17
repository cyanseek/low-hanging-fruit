"""Whole-run structural and referential-integrity verifier."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from low_hanging_fruit.models import (
    AgentOutput,
    GoldenEvalReport,
    OpportunityCard,
    RunManifest,
    SourceRecord,
    SourceSnapshot,
    VerificationRecord,
    verification_counts,
)
from low_hanging_fruit.runs import RUN_ARTIFACTS, read_json, validate_manifest_hashes
from low_hanging_fruit.schemas import validate_json
from low_hanging_fruit.verification.claims import strong_statuses_are_backed
from low_hanging_fruit.verification.evidence import SourceAuditor, evidence_records


@dataclass(frozen=True, slots=True)
class ValidationResult:
    valid: bool
    errors: tuple[str, ...]


class SchemaVerifier:
    name = "schema/run-bundle-v1"

    def validate(self, run_dir: Path) -> ValidationResult:
        errors: list[str] = []
        required = (*RUN_ARTIFACTS, "run-manifest.json")
        for name in required:
            if not (run_dir / name).is_file():
                errors.append(f"missing required file: {name}")
        if errors:
            return ValidationResult(False, tuple(errors))
        try:
            raw_output = read_json(run_dir / "agent-output.json")
            validate_json(raw_output, "agent-output.schema.json")
            output = AgentOutput.model_validate(raw_output)
            opportunities = [
                OpportunityCard.model_validate(item)
                for item in read_json(run_dir / "opportunities.json")
            ]
            sources = [
                SourceRecord.model_validate(item) for item in read_json(run_dir / "sources.json")
            ]
            snapshots = [
                SourceSnapshot.model_validate(item)
                for item in read_json(run_dir / "source-snapshots.json")
            ]
            records = [
                VerificationRecord.model_validate(item)
                for item in read_json(run_dir / "verification-records.json")
            ]
            manifest_raw = read_json(run_dir / "run-manifest.json")
            validate_json(manifest_raw, "research-run.schema.json")
            manifest = RunManifest.model_validate(manifest_raw)
            golden_path = run_dir / "golden-eval.json"
            if golden_path.is_file():
                golden_raw = read_json(golden_path)
                validate_json(golden_raw, "golden-eval.schema.json")
                GoldenEvalReport.model_validate(golden_raw)
        except (OSError, ValueError, ValidationError) as error:
            return ValidationResult(False, (f"schema validation failed: {error}",))
        if opportunities != output.opportunities:
            errors.append("opportunities.json differs from agent-output.json")
        if sources != output.sources:
            errors.append("sources.json differs from agent-output.json")
        opportunity_ids = [opportunity.id for opportunity in opportunities]
        if len(opportunity_ids) != len(set(opportunity_ids)):
            errors.append("opportunities.json contains duplicate opportunity IDs")
        source_ids = {source.id for source in sources}
        if len(source_ids) != len(sources):
            errors.append("sources.json contains duplicate source IDs")
        snapshot_ids = [snapshot.source_id for snapshot in snapshots]
        if len(snapshot_ids) != len(set(snapshot_ids)):
            errors.append("source-snapshots.json contains duplicate source IDs")
        missing_snapshots = sorted(source_ids - set(snapshot_ids))
        unexpected_snapshots = sorted(set(snapshot_ids) - source_ids)
        if missing_snapshots:
            errors.append("sources lack snapshots: " + ", ".join(missing_snapshots))
        if unexpected_snapshots:
            errors.append("snapshots reference unknown sources: " + ", ".join(unexpected_snapshots))
        record_ids = [record.id for record in records]
        if len(record_ids) != len(set(record_ids)):
            errors.append("verification-records.json contains duplicate record IDs")
        unknown_record_targets = sorted(
            {record.opportunity_id for record in records} - set(opportunity_ids)
        )
        if unknown_record_targets:
            errors.append(
                "verification records reference unknown opportunities: "
                + ", ".join(unknown_record_targets)
            )
        expected_evidence = {
            record.id: record.model_dump(exclude={"verified_at"})
            for record in evidence_records(output, snapshots)
        }
        actual_evidence = {
            record.id: record.model_dump(exclude={"verified_at"})
            for record in records
            if record.verifier == SourceAuditor.name
        }
        if actual_evidence != expected_evidence:
            errors.append("source audit verification records do not match source snapshots")
        for opportunity in opportunities:
            missing = sorted(set(opportunity.source_ids) - source_ids)
            if missing:
                errors.append(
                    f"{opportunity.id} references missing source IDs: {', '.join(missing)}"
                )
            expected = 0.30 * opportunity.impact + 0.25 * opportunity.ai_fit
            expected += 0.25 * opportunity.verifiability + 0.10 * opportunity.timing
            expected += 0.10 * opportunity.understandability
            if abs(opportunity.lhf_rank - round(expected, 2)) > 0.001:
                errors.append(f"{opportunity.id} has a non-deterministic LHF Rank")
        if manifest.source_count != len(sources):
            errors.append("manifest source_count does not match sources.json")
        if manifest.query != output.query:
            errors.append("manifest query does not match agent-output.json")
        if manifest.modes != output.modes or manifest.language != output.language:
            errors.append("manifest modes/language do not match agent-output.json")
        if manifest.verification_results != verification_counts(records):
            errors.append("manifest verification_results do not match verification records")
        artifact_names = {
            path.name
            for path in run_dir.iterdir()
            if path.is_file() and path.name != "run-manifest.json"
        }
        missing_hashes = sorted(artifact_names - set(manifest.artifact_files))
        if missing_hashes:
            errors.append("artifacts missing manifest hashes: " + ", ".join(missing_hashes))
        errors.extend(validate_manifest_hashes(run_dir, manifest))
        zh = (run_dir / "campaign.zh-CN.md").read_text(encoding="utf-8").strip()
        en = (run_dir / "campaign.en.md").read_text(encoding="utf-8").strip()
        if len(zh) < 20 or len(en) < 20:
            errors.append("both Campaign files must contain substantive text")
        backed, missing_backing = strong_statuses_are_backed(output, records)
        if not backed:
            errors.extend(
                f"strong status lacks independent backing: {item}" for item in missing_backing
            )
        return ValidationResult(not errors, tuple(errors))
