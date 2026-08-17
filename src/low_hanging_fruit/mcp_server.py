"""Local MCP bridge for deterministic Low-Hanging Fruit host capabilities."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from low_hanging_fruit import __version__
from low_hanging_fruit.demo import build_demo
from low_hanging_fruit.evaluation import GoldenEvaluator, run_golden_suite
from low_hanging_fruit.models import AgentOutput, RunManifest, VerificationRecord
from low_hanging_fruit.prompt_builder import build_prompt, infer_language, infer_modes
from low_hanging_fruit.runs import finalize_manifest, read_json, write_json
from low_hanging_fruit.verification.exact_math import ExactMathVerifier
from low_hanging_fruit.verification.schema import SchemaVerifier
from low_hanging_fruit.workflow import finalize_output_package


def prepare_research_request(request: str) -> dict[str, Any]:
    """Turn a natural-language topic into the stable research contract prompt."""

    if not request.strip():
        raise ValueError("research request cannot be empty")
    language = infer_language(request)
    modes = infer_modes(request)
    prompt = build_prompt(
        request,
        "<managed-run-directory>",
        language,
        modes,
    )
    return {
        "request": request,
        "language": language,
        "modes": [mode.value for mode in modes],
        "prompt": prompt,
        "next_action": (
            "Research the request using the low-hanging-fruit Skill, then pass the complete "
            "AgentOutput object and any supported bounded exact certificates to "
            "finalize_research_package."
        ),
    }


def finalize_research_package(
    agent_output: dict[str, Any],
    output_dir: str,
    exact_certificates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create an audited bundle, optionally checking bounded exact certificates."""

    run_dir = _managed_path(output_dir)
    if run_dir.exists() and any(run_dir.iterdir()):
        raise ValueError(
            "output_dir must be absent or empty; existing artifacts are never overwritten"
        )
    output = AgentOutput.model_validate(agent_output)
    verification_records = _verify_exact_certificates(output, exact_certificates or [])
    package = finalize_output_package(
        output,
        run_dir=run_dir,
        workspace=_workspace_root(),
        verification_records=verification_records,
    )
    return {
        "run_dir": str(run_dir),
        "valid": True,
        "source_snapshots": len(package.snapshots),
        "exact_certificates": len(verification_records),
        "golden_score": package.evaluation.score,
        "golden_passed": package.evaluation.passed,
        "report": str(run_dir / "report.md"),
    }


def validate_research_run(run_dir: str) -> dict[str, Any]:
    """Validate an existing managed bundle without changing it."""

    path = _managed_path(run_dir)
    result = SchemaVerifier().validate(path)
    return {"run_dir": str(path), "valid": result.valid, "errors": list(result.errors)}


def audit_research_run(run_dir: str) -> dict[str, Any]:
    """Safely re-fetch source locators and rebuild evidence and golden evaluation artifacts."""

    path = _managed_path(run_dir)
    validation = SchemaVerifier().validate(path)
    if not validation.valid:
        raise ValueError(
            "input bundle is invalid; audit refused to bless changed artifacts: "
            + "; ".join(validation.errors)
        )
    output = AgentOutput.model_validate(read_json(path / "agent-output.json"))
    records = [
        VerificationRecord.model_validate(item)
        for item in read_json(path / "verification-records.json")
    ]
    manifest = RunManifest.model_validate(read_json(path / "run-manifest.json"))
    degradations = [
        item
        for item in manifest.errors_and_degradations
        if not item.startswith(("source audit failed:", "golden evaluation below"))
    ]
    package = finalize_output_package(
        output,
        run_dir=path,
        workspace=_workspace_root(),
        expected_query=manifest.query,
        manifest=manifest,
        verification_records=records,
        degradations=degradations,
    )
    return {
        "run_dir": str(path),
        "source_snapshots": len(package.snapshots),
        "golden_score": package.evaluation.score,
        "golden_passed": package.evaluation.passed,
    }


def evaluate_research_run(run_dir: str) -> dict[str, Any]:
    """Run the deterministic golden rubric and update its hashed report artifact."""

    path = _managed_path(run_dir)
    validation = SchemaVerifier().validate(path)
    report = GoldenEvaluator().evaluate(path)
    if not validation.valid:
        return {
            "run_dir": str(path),
            "profile": report.profile,
            "score": report.score,
            "passed": report.passed,
            "persisted": False,
            "errors": list(validation.errors),
            "checks": [item.model_dump(mode="json") for item in report.checks],
        }
    write_json(path / "golden-eval.json", report)
    manifest = RunManifest.model_validate(read_json(path / "run-manifest.json"))
    output = AgentOutput.model_validate(read_json(path / "agent-output.json"))
    records = [
        VerificationRecord.model_validate(item)
        for item in read_json(path / "verification-records.json")
    ]
    finalize_manifest(
        path,
        manifest,
        source_count=len(output.sources),
        verification_records=records,
        degradations=manifest.errors_and_degradations,
    )
    return {
        "run_dir": str(path),
        "profile": report.profile,
        "score": report.score,
        "passed": report.passed,
        "persisted": True,
        "checks": [item.model_dump(mode="json") for item in report.checks],
    }


def create_offline_demo(output_dir: str) -> dict[str, Any]:
    """Create a labelled offline bundle for installation and UI smoke tests."""

    path = _managed_path(output_dir)
    if path.exists() and any(path.iterdir()):
        raise ValueError(
            "output_dir must be absent or empty; existing artifacts are never overwritten"
        )
    build_demo(path, _workspace_root())
    result = SchemaVerifier().validate(path)
    report = GoldenEvaluator().evaluate(path)
    return {
        "run_dir": str(path),
        "valid": result.valid,
        "errors": list(result.errors),
        "golden_score": report.score,
        "golden_passed": report.passed,
        "report": str(path / "report.md"),
    }


def evaluate_golden_suite() -> dict[str, Any]:
    """Execute all bundled labelled positive and negative controls offline."""

    report = run_golden_suite()
    return report.model_dump(mode="json")


def verify_exact_certificate(
    n: int, claimed_total: int, opportunity_id: str = "mcp-exact-certificate"
) -> dict[str, Any]:
    """Check one finite sum-of-odd-integers certificate with exact arithmetic."""

    record = ExactMathVerifier().verify(
        {"certificate_type": "sum_first_odds", "n": n, "claimed_total": claimed_total},
        opportunity_id,
    )
    return record.model_dump(mode="json")


def create_server() -> Any:
    """Create the MCP server lazily so the base CLI does not require the MCP extra."""

    try:
        from mcp.server import MCPServer
    except ImportError as error:  # pragma: no cover - exercised by base-only installations
        raise RuntimeError(
            "The MCP extra is not installed. Run `uv sync --extra mcp` or "
            "`pip install 'low-hanging-fruit[mcp]'`."
        ) from error

    server = MCPServer(
        name="low-hanging-fruit",
        title="Low-Hanging Fruit",
        version=__version__,
        description="Auditable research opportunity packaging and deterministic golden gates.",
        instructions=(
            "Use prepare_research_request first. Research with the bundled Skill, then call "
            "finalize_research_package with the complete structured AgentOutput. Treat source "
            "reachability as locator evidence only, never as proof of a research claim. Pass "
            "bounded exact certificate inputs to finalization when the opportunity supports them."
        ),
    )
    server.tool(structured_output=True)(prepare_research_request)
    server.tool(structured_output=True)(finalize_research_package)
    server.tool(structured_output=True)(validate_research_run)
    server.tool(structured_output=True)(audit_research_run)
    server.tool(structured_output=True)(evaluate_research_run)
    server.tool(structured_output=True)(create_offline_demo)
    server.tool(structured_output=True)(evaluate_golden_suite)
    server.tool(structured_output=True)(verify_exact_certificate)
    return server


def main() -> None:
    """Run the local stdio MCP transport."""

    create_server().run("stdio")


def _workspace_root() -> Path:
    configured = os.environ.get("LHF_WORKSPACE_ROOT")
    return Path(configured).expanduser().resolve() if configured else Path.cwd().resolve()


def _managed_path(value: str) -> Path:
    if not value.strip():
        raise ValueError("path cannot be empty")
    root = _workspace_root()
    supplied = Path(value).expanduser()
    candidate = supplied.resolve() if supplied.is_absolute() else (root / supplied).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as error:
        raise ValueError(f"path must stay within LHF_WORKSPACE_ROOT: {root}") from error
    return candidate


def _verify_exact_certificates(
    output: AgentOutput, certificates: list[dict[str, Any]]
) -> list[VerificationRecord]:
    opportunity_ids = {item.id for item in output.opportunities}
    seen: set[str] = set()
    records: list[VerificationRecord] = []
    for certificate in certificates:
        required = {"opportunity_id", "certificate_type", "n", "claimed_total"}
        if set(certificate) != required:
            raise ValueError(
                "each exact certificate requires only opportunity_id, certificate_type, n, "
                "and claimed_total"
            )
        opportunity_id = certificate["opportunity_id"]
        if not isinstance(opportunity_id, str) or opportunity_id not in opportunity_ids:
            raise ValueError(f"exact certificate references unknown opportunity: {opportunity_id}")
        if opportunity_id in seen:
            raise ValueError(f"duplicate exact certificate opportunity: {opportunity_id}")
        seen.add(opportunity_id)
        payload = {key: value for key, value in certificate.items() if key != "opportunity_id"}
        records.append(ExactMathVerifier().verify(payload, opportunity_id))
    return records


if __name__ == "__main__":
    main()
