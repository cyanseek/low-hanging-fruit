from __future__ import annotations

import json
from pathlib import Path

import pytest

from low_hanging_fruit.codex_runner import (
    CodexCapabilities,
    CodexUnavailableError,
    build_plan,
    parse_structured_output,
    probe_codex,
    write_plan,
)


def capabilities() -> CodexCapabilities:
    return CodexCapabilities(
        executable="/usr/local/bin/codex",
        version="codex-cli test",
        output_schema=True,
        output_last_message=True,
        sandbox=True,
        working_directory=True,
        skip_git_check=True,
        ephemeral=True,
        color=True,
    )


def test_command_is_argument_list_and_workspace_write(tmp_path: Path) -> None:
    workspace = tmp_path / "工作 space"
    workspace.mkdir()
    run_dir = tmp_path / "run path"
    run_dir.mkdir()
    schema = run_dir / "schema.json"
    schema.write_text("{}", encoding="utf-8")
    prompt = "A request with spaces; $(never-execute)"
    plan = build_plan(
        prompt=prompt,
        workspace=workspace,
        run_dir=run_dir,
        schema_path=schema,
        capabilities=capabilities(),
    )
    assert plan.arguments[0] == "/usr/local/bin/codex"
    assert plan.arguments[2:4] == ("--sandbox", "workspace-write")
    assert prompt not in plan.arguments
    assert plan.arguments[-1] == "-"
    assert "danger-full-access" not in plan.arguments
    write_plan(run_dir, plan, launched=False)
    metadata = json.loads((run_dir / "command-metadata.json").read_text(encoding="utf-8"))
    assert metadata["launched"] is False


def test_missing_codex_has_friendly_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("low_hanging_fruit.codex_runner.shutil.which", lambda _: None)
    with pytest.raises(CodexUnavailableError, match="Codex CLI was not found"):
        probe_codex()


def test_structured_output_rejects_non_object() -> None:
    with pytest.raises(Exception, match="JSON object"):
        parse_structured_output("[]")
