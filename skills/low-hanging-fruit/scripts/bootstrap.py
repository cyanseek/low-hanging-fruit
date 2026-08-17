#!/usr/bin/env python3
"""Launch the installed Low-Hanging Fruit CLI without shell interpolation."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def _project_root() -> Path | None:
    for parent in Path(__file__).resolve().parents:
        pyproject = parent / "pyproject.toml"
        if pyproject.is_file() and 'name = "low-hanging-fruit"' in pyproject.read_text(
            encoding="utf-8"
        ):
            return parent
    return None


def _bootstrap_cli() -> str | None:
    root = _project_root()
    if root is None:
        return None
    environment = root / ".venv"
    if not environment.exists():
        created = subprocess.run([sys.executable, "-m", "venv", str(environment)], check=False)
        if created.returncode != 0:
            return None
    python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    installed = subprocess.run(
        [str(python), "-m", "pip", "install", "--editable", str(root)], check=False
    )
    if installed.returncode != 0:
        return None
    candidate = environment / ("Scripts/lhf.exe" if sys.platform == "win32" else "bin/lhf")
    return str(candidate) if candidate.is_file() else None


def main() -> int:
    executable = shutil.which("lhf") or _bootstrap_cli()
    if executable is None:
        print(
            "The lhf CLI is not installed and no project checkout was found. "
            "The Agent Skill still works directly. For the CLI, run `uv tool install .` "
            "or `python -m pip install .` from a checkout.",
            file=sys.stderr,
        )
        return 2
    if not sys.argv[1:]:
        print('Usage: bootstrap.py "<research request>"', file=sys.stderr)
        return 2
    result = subprocess.run([executable, *sys.argv[1:]], check=False)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
