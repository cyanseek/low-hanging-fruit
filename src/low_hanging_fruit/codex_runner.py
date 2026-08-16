"""Capability-probed, structured `codex exec` bridge."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from low_hanging_fruit.runs import write_json
from low_hanging_fruit.security import redact


class CodexUnavailableError(RuntimeError):
    """Codex is absent, unusable, or not authenticated."""


class CodexExecutionError(RuntimeError):
    """Codex ran but did not produce an acceptable structured result."""


@dataclass(frozen=True, slots=True)
class CodexCapabilities:
    executable: str
    version: str | None
    output_schema: bool
    output_last_message: bool
    sandbox: bool
    working_directory: bool
    skip_git_check: bool
    ephemeral: bool
    color: bool


@dataclass(frozen=True, slots=True)
class CodexPlan:
    arguments: tuple[str, ...]
    prompt_sha256: str
    sandbox: str
    capabilities: CodexCapabilities


@dataclass(frozen=True, slots=True)
class CodexResult:
    returncode: int
    stdout: str
    stderr: str
    last_message: str
    timed_out: bool


def probe_codex(*, required: bool = True) -> CodexCapabilities:
    executable = shutil.which("codex")
    if executable is None:
        if required:
            raise CodexUnavailableError(
                "Codex CLI was not found. Install it, run `codex login`, then retry. "
                "Offline commands such as `lhf demo` still work."
            )
        executable = "codex"
        help_text = (
            "--output-schema --output-last-message --sandbox --cd --skip-git-repo-check --ephemeral"
        )
        return _capabilities(executable, None, help_text)
    version_result = subprocess.run(  # noqa: S603
        [executable, "--version"], capture_output=True, text=True, check=False, timeout=5
    )
    help_result = subprocess.run(  # noqa: S603
        [executable, "exec", "--help"], capture_output=True, text=True, check=False, timeout=5
    )
    if help_result.returncode != 0:
        raise CodexUnavailableError("Codex CLI exists but `codex exec --help` failed.")
    version = version_result.stdout.strip() if version_result.returncode == 0 else None
    return _capabilities(executable, version, help_result.stdout)


def _capabilities(executable: str, version: str | None, help_text: str) -> CodexCapabilities:
    return CodexCapabilities(
        executable=executable,
        version=version,
        output_schema="--output-schema" in help_text,
        output_last_message="--output-last-message" in help_text,
        sandbox="--sandbox" in help_text,
        working_directory="--cd" in help_text or "--cd <" in help_text,
        skip_git_check="--skip-git-repo-check" in help_text,
        ephemeral="--ephemeral" in help_text,
        color="--color" in help_text,
    )


def codex_login_status(capabilities: CodexCapabilities) -> bool | None:
    if not Path(capabilities.executable).is_file():
        return None
    try:
        result = subprocess.run(  # noqa: S603 - capability-probed trusted executable
            [capabilities.executable, "login", "status"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = f"{result.stdout}\n{result.stderr}".lower()
    if result.returncode == 0 and "logged in" in output:
        return True
    if "not logged in" in output or "login required" in output:
        return False
    return None


def build_plan(
    *,
    prompt: str,
    workspace: Path,
    run_dir: Path,
    schema_path: Path,
    capabilities: CodexCapabilities,
) -> CodexPlan:
    arguments = [capabilities.executable, "exec"]
    if capabilities.sandbox:
        arguments.extend(["--sandbox", "workspace-write"])
    if capabilities.working_directory:
        arguments.extend(["--cd", str(workspace.resolve())])
    if capabilities.output_schema:
        arguments.extend(["--output-schema", str(schema_path.resolve())])
    if capabilities.output_last_message:
        arguments.extend(
            ["--output-last-message", str((run_dir / "codex-last-message.md").resolve())]
        )
    if capabilities.skip_git_check and not (workspace / ".git").exists():
        arguments.append("--skip-git-repo-check")
    if capabilities.ephemeral:
        arguments.append("--ephemeral")
    if capabilities.color:
        arguments.extend(["--color", "never"])
    arguments.append("-")
    return CodexPlan(
        arguments=tuple(arguments),
        prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
        sandbox="workspace-write",
        capabilities=capabilities,
    )


def write_plan(run_dir: Path, plan: CodexPlan, *, launched: bool) -> None:
    payload = {
        "arguments": list(plan.arguments),
        "prompt_sha256": plan.prompt_sha256,
        "sandbox": plan.sandbox,
        "launched": launched,
        "capabilities": asdict(plan.capabilities),
    }
    write_json(run_dir / "command-metadata.json", payload)


def run_codex(
    plan: CodexPlan,
    *,
    prompt: str,
    workspace: Path,
    run_dir: Path,
    timeout: float,
) -> CodexResult:
    environment = os.environ.copy()
    environment["LHF_RUN_CONTEXT"] = "codex-bridge"
    environment["LHF_RUN_DIR"] = str(run_dir.resolve())
    process = subprocess.Popen(  # noqa: S603
        list(plan.arguments),
        cwd=workspace,
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    timed_out = False
    try:
        stdout, stderr = process.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        process.terminate()
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
    except KeyboardInterrupt:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
        raise
    safe_stdout = redact(stdout)
    safe_stderr = redact(stderr)
    (run_dir / "codex-events.jsonl").write_text(safe_stdout, encoding="utf-8")
    (run_dir / "codex-stderr.log").write_text(safe_stderr, encoding="utf-8")
    message_path = run_dir / "codex-last-message.md"
    last_message = (
        message_path.read_text(encoding="utf-8") if message_path.is_file() else safe_stdout
    )
    if not message_path.is_file():
        message_path.write_text(last_message, encoding="utf-8")
    return CodexResult(
        returncode=124 if timed_out else process.returncode,
        stdout=safe_stdout,
        stderr=safe_stderr,
        last_message=last_message,
        timed_out=timed_out,
    )


def parse_structured_output(message: str) -> dict[str, object]:
    try:
        payload = json.loads(message)
    except json.JSONDecodeError as error:
        raise CodexExecutionError(
            "Codex finished without valid structured JSON; inspect codex-last-message.md."
        ) from error
    if not isinstance(payload, dict):
        raise CodexExecutionError("Codex structured output must be a JSON object.")
    return payload
