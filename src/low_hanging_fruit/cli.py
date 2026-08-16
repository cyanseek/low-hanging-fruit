"""Friendly Typer command-line interface."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from low_hanging_fruit import __version__
from low_hanging_fruit.cache import FileCache
from low_hanging_fruit.codex_runner import (
    CodexExecutionError,
    CodexUnavailableError,
    codex_login_status,
    probe_codex,
)
from low_hanging_fruit.models import AgentOutput, RunManifest, VerificationRecord
from low_hanging_fruit.reporting import render_bundle
from low_hanging_fruit.runs import finalize_manifest, read_json
from low_hanging_fruit.skill_installer import (
    SkillInstallError,
    install_skill,
    skill_status,
    uninstall_skill,
)
from low_hanging_fruit.verification.schema import SchemaVerifier
from low_hanging_fruit.workflow import execute_request

console = Console()
error_console = Console(stderr=True)
app = typer.Typer(
    name="lhf",
    no_args_is_help=True,
    add_completion=False,
    help="Find high-impact research problems AI can solve and verify next.",
    epilog='Example: lhf "Find verifiable mathematics or LLM research opportunities"',
)


def _emit(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        typer.echo(json.dumps(payload, ensure_ascii=False))
    else:
        for key, value in payload.items():
            console.print(f"[bold]{key.replace('_', ' ').title()}:[/bold] {value}")


@app.command("run")
def run_command(
    request: Annotated[str, typer.Argument(help="One natural-language research request.")],
    output_dir: Annotated[
        Path | None, typer.Option("--output-dir", help="Parent directory for the dated run.")
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Plan without launching Codex.")
    ] = False,
    no_install_skill: Annotated[
        bool, typer.Option("--no-install-skill", help="Do not install/update the user Skill.")
    ] = False,
    timeout: Annotated[float, typer.Option("--timeout", min=1)] = 900,
    as_json: Annotated[
        bool, typer.Option("--json", help="Emit machine-readable CLI output.")
    ] = False,
) -> None:
    """Run discovery and verification through the current Codex login."""

    try:
        outcome = execute_request(
            request,
            workspace=Path.cwd(),
            output_base=output_dir,
            dry_run=dry_run,
            install_user_skill=not no_install_skill,
            timeout=timeout,
        )
    except (
        ValueError,
        OSError,
        SkillInstallError,
        CodexUnavailableError,
        CodexExecutionError,
    ) as error:
        error_console.print(f"[red]Error:[/red] {error}")
        raise typer.Exit(code=2) from None
    payload: dict[str, object] = {"run_dir": str(outcome.run_dir), "dry_run": outcome.dry_run}
    if outcome.output:
        leader = max(outcome.output.opportunities, key=lambda item: item.lhf_rank)
        payload.update(
            {
                "best_next_step": outcome.output.best_next_step,
                "top_opportunity": leader.title_en,
                "largest_uncertainty": outcome.output.largest_uncertainty,
                "report": str(outcome.run_dir / "report.md"),
            }
        )
    _emit(payload, as_json)


@app.command("demo")
def demo_command(
    output_dir: Annotated[
        Path, typer.Option("--output-dir", help="Exact directory for the offline bundle.")
    ] = Path("low-hanging-fruit-runs/offline-demo"),
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Generate a complete report with no network, Codex, or API key."""

    try:
        from low_hanging_fruit.demo import build_demo

        manifest = build_demo(output_dir, Path.cwd())
        result = SchemaVerifier().validate(output_dir)
    except (OSError, TypeError, ValueError) as error:
        error_console.print(f"[red]Demo failed:[/red] {error}")
        raise typer.Exit(code=2) from None
    if not result.valid:
        error_console.print("[red]Demo validation failed:[/red] " + "; ".join(result.errors))
        raise typer.Exit(code=2)
    _emit(
        {
            "run_dir": str(output_dir),
            "valid": True,
            "sources": manifest.source_count,
            "report": str(output_dir / "report.md"),
        },
        as_json,
    )


@app.command("doctor")
def doctor_command(as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """Check local prerequisites without reading authentication files."""

    try:
        capabilities = probe_codex(required=False)
        diagnostic_error: str | None = None
    except CodexUnavailableError as error:
        capabilities = None
        diagnostic_error = str(error)
    login = codex_login_status(capabilities) if capabilities else None
    status = skill_status()
    payload: dict[str, object] = {
        "python": sys.version.split()[0],
        "codex_found": bool(shutil.which("codex")),
        "codex_version": capabilities.version if capabilities else None,
        "codex_logged_in": login,
        "structured_output": capabilities.output_schema if capabilities else False,
        "skill_installed": status.installed,
        "skill_current": status.current,
        "offline_commands": "available",
        "error": diagnostic_error,
    }
    _emit(payload, as_json)


@app.command("install-skill")
def install_skill_command(
    force: Annotated[bool, typer.Option("--force")] = False,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Install or update only manifest-owned user Skill files."""

    try:
        status = install_skill(force=force)
    except SkillInstallError as error:
        error_console.print(f"[red]Install refused:[/red] {error}")
        raise typer.Exit(code=2) from None
    _emit(
        {"installed": status.installed, "current": status.current, "path": str(status.path)},
        as_json,
    )


@app.command("uninstall-skill")
def uninstall_skill_command(
    force: Annotated[bool, typer.Option("--force")] = False,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Remove only files owned by the Low-Hanging Fruit manifest."""

    try:
        removed = uninstall_skill(force=force)
    except SkillInstallError as error:
        error_console.print(f"[red]Uninstall failed:[/red] {error}")
        raise typer.Exit(code=2) from None
    _emit({"removed_files": len(removed)}, as_json)


@app.command("skill-status")
def skill_status_command(as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """Report whether the user Skill matches the bundled version."""

    status = skill_status()
    _emit(
        {
            "installed": status.installed,
            "current": status.current,
            "version": status.version,
            "path": str(status.path),
            "changed_files": list(status.changed_files),
        },
        as_json,
    )


@app.command("validate")
def validate_command(
    run_dir: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Validate schemas, references, Campaigns, statuses, and artifact hashes."""

    result = SchemaVerifier().validate(run_dir)
    _emit({"valid": result.valid, "errors": list(result.errors), "run_dir": str(run_dir)}, as_json)
    if not result.valid:
        raise typer.Exit(code=1)


@app.command("render")
def render_command(
    run_dir: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Re-render Markdown and static HTML from a validated structured run."""

    try:
        output = AgentOutput.model_validate(read_json(run_dir / "agent-output.json"))
        records = [
            VerificationRecord.model_validate(item)
            for item in read_json(run_dir / "verification-records.json")
        ]
        manifest = RunManifest.model_validate(read_json(run_dir / "run-manifest.json"))
        render_bundle(output, records, run_dir)
        finalize_manifest(
            run_dir,
            manifest,
            source_count=len(output.sources),
            verification_records=records,
            degradations=manifest.errors_and_degradations,
        )
    except (OSError, ValueError) as error:
        error_console.print(f"[red]Render failed:[/red] {error}")
        raise typer.Exit(code=2) from None
    _emit({"rendered": True, "report": str(run_dir / "report.md")}, as_json)


@app.command("version")
def version_command() -> None:
    """Print the installed version."""

    typer.echo(__version__)


@app.command("clear-cache")
def clear_cache_command(as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """Delete only the Low-Hanging Fruit HTTP cache."""

    count = FileCache().clear()
    _emit({"removed_files": count}, as_json)


def main() -> None:
    commands = {
        "run",
        "demo",
        "doctor",
        "install-skill",
        "uninstall-skill",
        "skill-status",
        "validate",
        "render",
        "version",
        "clear-cache",
    }
    arguments = sys.argv[1:]
    if arguments and not arguments[0].startswith("-") and arguments[0] not in commands:
        sys.argv.insert(1, "run")
    app()


if __name__ == "__main__":
    main()
