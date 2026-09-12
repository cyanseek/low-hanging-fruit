"""End-to-end live, bridge, and deterministic package orchestration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from low_hanging_fruit.assessment.scoring import rescore_opportunity
from low_hanging_fruit.codex_runner import (
    CodexExecutionError,
    CodexUnavailableError,
    build_plan,
    codex_login_status,
    parse_structured_output,
    probe_codex,
    run_codex,
    write_plan,
)
from low_hanging_fruit.evaluation import GoldenEvaluator
from low_hanging_fruit.models import (
    AgentOutput,
    Assessment,
    ExecutionStatus,
    GoldenEvalReport,
    RunManifest,
    SourceSnapshot,
    VerificationRecord,
    VerificationStatus,
)
from low_hanging_fruit.prompt_builder import build_prompt, infer_language, infer_modes
from low_hanging_fruit.reporting import render_bundle
from low_hanging_fruit.runs import (
    create_run_dir,
    finalize_manifest,
    initial_manifest,
    sha256_bytes,
    stable_json_bytes,
    utc_now,
    write_json,
)
from low_hanging_fruit.skill_installer import install_skill
from low_hanging_fruit.sources import default_adapters
from low_hanging_fruit.sources.base import SourceQuery, search_all
from low_hanging_fruit.verification.claims import normalize_unbacked_claims
from low_hanging_fruit.verification.evidence import SourceAuditor, evidence_records
from low_hanging_fruit.verification.schema import SchemaVerifier


@dataclass(frozen=True, slots=True)
class FinalizedPackage:
    output: AgentOutput
    records: list[VerificationRecord]
    snapshots: list[SourceSnapshot]
    manifest: RunManifest
    evaluation: GoldenEvalReport


@dataclass(frozen=True, slots=True)
class RunOutcome:
    run_dir: Path
    dry_run: bool
    output: AgentOutput | None
    evaluation: GoldenEvalReport | None = None


def execute_request(
    request: str,
    *,
    workspace: Path,
    output_base: Path | None = None,
    dry_run: bool = False,
    install_user_skill: bool = True,
    timeout: float = 900,
    source_preflight: bool = True,
    source_auditor: SourceAuditor | None = None,
) -> RunOutcome:
    if not request.strip():
        raise ValueError("research request cannot be empty")
    language = infer_language(request)
    modes = infer_modes(request)
    base = output_base or workspace / "low-hanging-fruit-runs"
    run_dir = create_run_dir(base, request)
    schema_path = run_dir / "agent-output.schema.json"
    schema_path.write_text(
        json.dumps(AgentOutput.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    capabilities = probe_codex(required=not dry_run)
    candidates = []
    degradations: list[str] = []
    if not dry_run:
        if install_user_skill:
            install_skill()
        if codex_login_status(capabilities) is False:
            raise CodexUnavailableError(
                "Codex CLI is installed but not logged in. Run `codex login`, then retry. "
                "Offline commands such as `lhf demo` still work."
            )
        if source_preflight:
            try:
                search = search_all(default_adapters(), SourceQuery(request, limit=2))
                candidates = search.records
                degradations.extend(search.degradations)
            except (OSError, TypeError, ValueError) as error:
                degradations.append(f"source preflight failed safely: {error}")
        else:
            degradations.append("source preflight disabled by caller")

    prompt = build_prompt(
        request,
        str(run_dir.resolve()),
        language,
        modes,
        candidates,
        degradations,
    )
    (run_dir / "codex-prompt.md").write_text(prompt, encoding="utf-8")
    plan = build_plan(
        prompt=prompt,
        workspace=workspace,
        run_dir=run_dir,
        schema_path=schema_path,
        capabilities=capabilities,
    )
    manifest = initial_manifest(
        query=request,
        modes=modes,
        language=language,
        workspace=workspace,
        command_arguments=list(plan.arguments),
        codex_version=capabilities.version,
    )
    write_json(run_dir / "run-manifest.json", manifest)
    if dry_run:
        write_plan(run_dir, plan, launched=False)
        (run_dir / "codex-last-message.md").write_text(
            "Dry run only: Codex was not launched.\n", encoding="utf-8"
        )
        (run_dir / "codex-stderr.log").write_text("", encoding="utf-8")
        (run_dir / "codex-events.jsonl").write_text("", encoding="utf-8")
        finalize_manifest(
            run_dir,
            manifest,
            source_count=0,
            verification_records=[],
            degradations=[
                "Dry run: no Codex call, source search, or report rendering was attempted."
            ],
        )
        return RunOutcome(run_dir, True, None)

    write_plan(run_dir, plan, launched=True)
    result = run_codex(plan, prompt=prompt, workspace=workspace, run_dir=run_dir, timeout=timeout)
    if result.returncode != 0:
        degradation = (
            "Codex timed out." if result.timed_out else f"Codex exited with {result.returncode}."
        )
        finalize_manifest(
            run_dir,
            manifest,
            source_count=0,
            verification_records=[],
            degradations=[*degradations, degradation],
        )
        raise CodexExecutionError(f"{degradation} Inspect {run_dir / 'codex-stderr.log'}")

    output = AgentOutput.model_validate(parse_structured_output(result.last_message))
    package = finalize_output_package(
        output,
        run_dir=run_dir,
        workspace=workspace,
        expected_query=request,
        manifest=manifest,
        degradations=degradations,
        source_auditor=source_auditor,
    )
    return RunOutcome(run_dir, False, package.output, package.evaluation)


def finalize_output_package(
    output: AgentOutput,
    *,
    run_dir: Path,
    workspace: Path,
    expected_query: str | None = None,
    manifest: RunManifest | None = None,
    verification_records: list[VerificationRecord] | None = None,
    degradations: list[str] | None = None,
    source_auditor: SourceAuditor | None = None,
) -> FinalizedPackage:
    """Apply deterministic rescoring, evidence audit, rendering, hashing, and eval gates."""

    run_dir.mkdir(parents=True, exist_ok=True)
    records = [
        record
        for record in (verification_records or [])
        if record.verifier != SourceAuditor.name and record.id != "verify-agent-output-schema"
    ]
    rescored = [rescore_opportunity(opportunity) for opportunity in output.opportunities]
    output = normalize_unbacked_claims(
        output.model_copy(update={"opportunities": rescored}), records
    )
    records.append(_structured_output_record(output, expected_query or output.query))
    snapshots = (source_auditor or SourceAuditor()).audit(output.sources)
    records.extend(evidence_records(output, snapshots))
    write_json(run_dir / "source-snapshots.json", snapshots)
    _ensure_host_artifacts(run_dir)
    render_bundle(output, records, run_dir)
    active_manifest = manifest or initial_manifest(
        query=output.query,
        modes=output.modes,
        language=output.language,
        workspace=workspace,
        command_arguments=["mcp", "finalize-research-package"],
    )
    audit_degradations = [
        f"source audit failed: {snapshot.source_id}: {'; '.join(snapshot.errors)}"
        for snapshot in snapshots
        if snapshot.execution_status is ExecutionStatus.FAILED
    ]
    all_degradations = [*(degradations or []), *audit_degradations]
    active_manifest = finalize_manifest(
        run_dir,
        active_manifest,
        source_count=len(output.sources),
        verification_records=records,
        degradations=all_degradations,
    )
    _require_valid_bundle(run_dir)
    evaluation = GoldenEvaluator().evaluate(run_dir)
    write_json(run_dir / "golden-eval.json", evaluation)
    if not evaluation.passed:
        all_degradations.append(
            f"golden evaluation below acceptance gate: score={evaluation.score:.2f}"
        )
    active_manifest = finalize_manifest(
        run_dir,
        active_manifest,
        source_count=len(output.sources),
        verification_records=records,
        degradations=all_degradations,
    )
    _require_valid_bundle(run_dir)
    return FinalizedPackage(output, records, snapshots, active_manifest, evaluation)


def _ensure_host_artifacts(run_dir: Path) -> None:
    defaults = {
        "codex-last-message.md": "Package finalized through deterministic host tools.\n",
        "codex-stderr.log": "",
        "codex-events.jsonl": "",
    }
    for name, content in defaults.items():
        path = run_dir / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")
    metadata = run_dir / "command-metadata.json"
    if not metadata.exists():
        write_json(
            metadata,
            {
                "arguments": ["mcp", "finalize-research-package"],
                "sandbox": "host-managed",
                "launched": False,
                "mcp": True,
            },
        )


def _require_valid_bundle(run_dir: Path) -> None:
    validation = SchemaVerifier().validate(run_dir)
    if not validation.valid:
        raise CodexExecutionError(
            "Rendered bundle validation failed: " + "; ".join(validation.errors)
        )


def _structured_output_record(output: AgentOutput, request: str) -> VerificationRecord:
    dumped = output.model_dump(mode="json")
    query_matches = output.query.strip() == request.strip()
    audit = {
        "schema": "valid",
        "query_matches": query_matches,
        "opportunity_count": len(output.opportunities),
    }
    return VerificationRecord(
        id="verify-agent-output-schema",
        opportunity_id=output.opportunities[0].id,
        correctness=Assessment.UNKNOWN,
        statement_match=Assessment.PASSED if query_matches else Assessment.FAILED,
        novelty=Assessment.PENDING,
        verifier="schema/agent-output-v1",
        input_hash=sha256_bytes(stable_json_bytes(dumped)),
        output_hash=sha256_bytes(stable_json_bytes(audit)),
        execution_status=ExecutionStatus.COMPLETED,
        status=VerificationStatus.SANITY_CHECKED,
        conclusion="Structured output passed the stable schema and deterministic rescoring.",
        checks=["Pydantic strict model", "LHF Rank recomputation", "run bundle validation"],
        limitations=[
            "This structural check does not establish correctness or novelty of research claims."
        ],
        verified_at=utc_now(),
        independent_of_generation=True,
    )


# Backward-compatible private name retained for existing callers and v0.1 tests.
_normalize_unbacked_claims = normalize_unbacked_claims
