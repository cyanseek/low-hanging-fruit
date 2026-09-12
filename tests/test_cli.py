from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from low_hanging_fruit import cli

runner = CliRunner()


def test_help_shows_one_sentence_example() -> None:
    result = runner.invoke(cli.app, ["--help"])
    assert result.exit_code == 0
    assert "Find high-impact research problems" in result.stdout
    assert 'Example: lhf "Find verifiable' in result.stdout


def test_demo_and_validate_cli(tmp_path: Path) -> None:
    run_dir = tmp_path / "离线 demo"
    demo = runner.invoke(cli.app, ["demo", "--output-dir", str(run_dir), "--json"])
    assert demo.exit_code == 0, demo.stdout
    assert json.loads(demo.stdout)["valid"] is True
    assert json.loads(demo.stdout)["golden_score"] == 100
    validation = runner.invoke(cli.app, ["validate", str(run_dir), "--json"])
    assert validation.exit_code == 0
    assert json.loads(validation.stdout)["valid"] is True
    rendered = runner.invoke(cli.app, ["render", str(run_dir), "--json"])
    assert rendered.exit_code == 0
    assert json.loads(rendered.stdout)["rendered"] is True
    assert runner.invoke(cli.app, ["validate", str(run_dir), "--json"]).exit_code == 0
    evaluated = runner.invoke(cli.app, ["eval", str(run_dir), "--json"])
    assert evaluated.exit_code == 0, evaluated.stdout
    assert json.loads(evaluated.stdout)["score"] == 100
    audited = runner.invoke(cli.app, ["audit", str(run_dir), "--json"])
    assert audited.exit_code == 0, audited.stdout
    assert json.loads(audited.stdout)["golden_passed"] is True


def test_golden_suite_cli() -> None:
    result = runner.invoke(cli.app, ["eval", "--json"])
    assert result.exit_code == 0, result.stdout
    payload = json.loads(result.stdout)
    assert payload["passed"] is True
    assert payload["passed_cases"] == payload["total_cases"] == 5


def test_eval_refuses_to_rehash_tampered_bundle(demo_bundle: Path, tmp_path: Path) -> None:
    run_dir = tmp_path / "tampered"
    shutil.copytree(demo_bundle, run_dir)
    manifest_before = (run_dir / "run-manifest.json").read_bytes()
    (run_dir / "report.md").write_text("tampered\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["eval", str(run_dir), "--json"])
    assert result.exit_code == 1
    assert json.loads(result.stdout)["persisted"] is False
    assert (run_dir / "run-manifest.json").read_bytes() == manifest_before


def test_dry_run_has_no_user_skill_side_effect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    codex_home = tmp_path / "codex-home"
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    output_base = tmp_path / "runs with spaces"
    result = runner.invoke(
        cli.app,
        [
            "run",
            "帮我找可验证的机会",
            "--dry-run",
            "--output-dir",
            str(output_base),
            "--json",
        ],
    )
    assert result.exit_code == 0, result.stdout
    payload = json.loads(result.stdout)
    assert payload["dry_run"] is True
    assert not codex_home.exists()
    metadata = json.loads(
        (Path(payload["run_dir"]) / "command-metadata.json").read_text(encoding="utf-8")
    )
    assert metadata["launched"] is False
    assert metadata["sandbox"] == "workspace-write"


def test_main_inserts_run_for_one_sentence(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []
    monkeypatch.setattr(sys, "argv", ["lhf", "one sentence"])
    monkeypatch.setattr(cli, "app", lambda: seen.extend(sys.argv))
    cli.main()
    assert seen == ["lhf", "run", "one sentence"]
