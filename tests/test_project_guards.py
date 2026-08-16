from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path


def public_files(root: Path) -> list[Path]:
    excluded = {".git", ".venv", ".tmp", "mydoc_local_lowhanging", "dist", "build"}
    return [
        path
        for path in root.rglob("*")
        if path.is_file() and not any(part in excluded for part in path.relative_to(root).parts)
    ]


def test_rejected_brand_is_absent_from_public_project(project_root: Path) -> None:
    forbidden = "Research" + "Fruit"
    hits = []
    for path in public_files(project_root):
        if path.suffix in {
            ".py",
            ".md",
            ".toml",
            ".yaml",
            ".yml",
            ".json",
        } and forbidden in path.read_text(encoding="utf-8", errors="ignore"):
            hits.append(str(path.relative_to(project_root)))
    assert hits == []


def test_python_subprocesses_never_use_shell_true(project_root: Path) -> None:
    hits: list[str] = []
    for path in public_files(project_root):
        if path.suffix != ".py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for keyword in node.keywords:
                    if (
                        keyword.arg == "shell"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is True
                    ):
                        hits.append(str(path.relative_to(project_root)))
    assert hits == []


def test_skill_sync_and_bilingual_checks(project_root: Path) -> None:
    for script, arguments in (
        ("scripts/sync_skill.py", ["--check"]),
        ("scripts/check_bilingual_parity.py", []),
    ):
        result = subprocess.run(
            [sys.executable, script, *arguments],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
