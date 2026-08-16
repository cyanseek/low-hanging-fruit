"""Whole-run structural and referential-integrity verifier."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from low_hanging_fruit.models import (
    AgentOutput,
    OpportunityCard,
    RunManifest,
    SourceRecord,
    VerificationRecord,
    VerificationStatus,
)
from low_hanging_fruit.runs import RUN_ARTIFACTS, read_json, validate_manifest_hashes
from low_hanging_fruit.schemas import validate_json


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
            records = [
                VerificationRecord.model_validate(item)
                for item in read_json(run_dir / "verification-records.json")
            ]
            manifest_raw = read_json(run_dir / "run-manifest.json")
            validate_json(manifest_raw, "research-run.schema.json")
            manifest = RunManifest.model_validate(manifest_raw)
        except (OSError, ValueError, ValidationError) as error:
            return ValidationResult(False, (f"schema validation failed: {error}",))
        if opportunities != output.opportunities:
            errors.append("opportunities.json differs from agent-output.json")
        if sources != output.sources:
            errors.append("sources.json differs from agent-output.json")
        source_ids = {source.id for source in sources}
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
        errors.extend(validate_manifest_hashes(run_dir, manifest))
        zh = (run_dir / "campaign.zh-CN.md").read_text(encoding="utf-8").strip()
        en = (run_dir / "campaign.en.md").read_text(encoding="utf-8").strip()
        if len(zh) < 20 or len(en) < 20:
            errors.append("both Campaign files must contain substantive text")
        by_opportunity: dict[str, set[VerificationStatus]] = {}
        for record in records:
            by_opportunity.setdefault(record.opportunity_id, set()).add(record.status)
        for opportunity in opportunities:
            if opportunity.current_status in {
                VerificationStatus.MECHANICALLY_VERIFIED,
                VerificationStatus.REJECTED,
            } and opportunity.current_status not in by_opportunity.get(opportunity.id, set()):
                errors.append(f"{opportunity.id} status lacks a matching verification record")
        return ValidationResult(not errors, tuple(errors))
