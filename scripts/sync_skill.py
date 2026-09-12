#!/usr/bin/env python3
"""Synchronize the canonical repository Skill into package data."""

from __future__ import annotations

import argparse
import filecmp
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".agents" / "skills" / "low-hanging-fruit"
TARGETS = (
    ROOT / "src" / "low_hanging_fruit" / "bundled_skill",
    ROOT / "skills" / "low-hanging-fruit",
)


def relative_files(root: Path) -> set[Path]:
    return {path.relative_to(root) for path in root.rglob("*") if path.is_file()}


def is_synced() -> bool:
    source_files = relative_files(SOURCE)
    return all(
        source_files == (relative_files(target) if target.exists() else set())
        and all(
            filecmp.cmp(SOURCE / relative, target / relative, shallow=False)
            for relative in source_files
        )
        for target in TARGETS
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        if not is_synced():
            print("bundled Skill differs; run: uv run python scripts/sync_skill.py")
            return 1
        print("bundled Skill is synchronized")
        return 0
    for target in TARGETS:
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(SOURCE, target)
    print(f"synchronized {len(relative_files(SOURCE))} Skill files to {len(TARGETS)} targets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
