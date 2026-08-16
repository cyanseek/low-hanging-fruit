#!/usr/bin/env python3
"""Remove only generated build and test directories inside this repository."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = (".tmp", ".pytest_cache", ".mypy_cache", ".ruff_cache", "build", "dist")


def main() -> None:
    for relative in TARGETS:
        target = ROOT / relative
        if target.is_dir():
            shutil.rmtree(target)
            print(f"removed {relative}")


if __name__ == "__main__":
    main()
