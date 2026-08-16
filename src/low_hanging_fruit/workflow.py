"""End-to-end live and dry-run orchestration."""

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
from low_hanging_fruit.models import (
    AgentOutput,
    Assessment,
    ExecutionStatus,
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
from low_hanging_fruit.verification.schema import SchemaVerifier


@dataclass(frozen=True, slots=True)
class RunOutcome:
    run_dir: Path
    dry_run: bool
    output: AgentOutput | None


def execute_request(
    request: str,
    *,
    workspace: Path,
    output_base: Path | None = None,
    dry_run: bool = False,
    install_user_skill: bool = True,
    timeout: float = 900,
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
    prompt = build_prompt(request, str(run_dir.resolve()), language, modes)
    (run_dir / "codex-prompt.md").write_text(prompt, encoding="utf-8")
    capabilities = probe_codex(required=not dry_run)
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
    if install_user_skill:
        install_skill()
    if codex_login_status(capabilities) is False:
        raise CodexUnavailableError(
            "Codex CLI is installed but not logged in. Run `codex login`, then retry. "
            "Offline commands such as `lhf demo` still work."
        )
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
            degradations=[degradation],
        )
        raise CodexExecutionError(f"{degradation} Inspect {run_dir / 'codex-stderr.log'}")
    output = AgentOutput.model_validate(parse_structured_output(result.last_message))
    rescored = [rescore_opportunity(opportunity) for opportunity in output.opportunities]
    output = _normalize_unbacked_claims(output.model_copy(update={"opportunities": rescored}))
    record = _structured_output_record(output, request)
    records = [record]
    render_bundle(output, records, run_dir)
    finalize_manifest(
        run_dir,
        manifest,
        source_count=len(output.sources),
        verification_records=records,
    )
    validation = SchemaVerifier().validate(run_dir)
    if not validation.valid:
        raise CodexExecutionError(
            "Rendered bundle validation failed: " + "; ".join(validation.errors)
        )
    return RunOutcome(run_dir, False, output)


def _normalize_unbacked_claims(output: AgentOutput) -> AgentOutput:
    strong_statuses = {
        VerificationStatus.MECHANICALLY_VERIFIED,
        VerificationStatus.INDEPENDENTLY_REPRODUCED,
        VerificationStatus.STATEMENT_MATCHED,
        VerificationStatus.REJECTED,
    }
    downgraded: list[str] = []
    opportunities = []
    for opportunity in output.opportunities:
        if opportunity.current_status not in strong_statuses:
            opportunities.append(opportunity)
            continue
        downgraded.append(f"{opportunity.id}:{opportunity.current_status.value}")
        opportunities.append(
            opportunity.model_copy(
                update={
                    "current_status": VerificationStatus.SANITY_CHECKED,
                    "uncertainties": [
                        *opportunity.uncertainties,
                        "The Python host downgraded the model-emitted strong status because no "
                        "independent verification record was supplied.",
                    ],
                }
            )
        )
    if not downgraded:
        return output
    note = "Host claim guard downgraded unbacked model statuses to sanity_checked: " + ", ".join(
        downgraded
    )
    return output.model_copy(
        update={
            "opportunities": opportunities,
            "pilot": "Model-reported pilot; not independently executed by the Python host. "
            + output.pilot,
            "verification_summary": "Host structural check only; research correctness remains "
            "unverified without an independent record. " + output.verification_summary,
            "limitations": [*output.limitations, note],
        }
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
