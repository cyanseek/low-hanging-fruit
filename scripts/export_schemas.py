#!/usr/bin/env python3
"""Regenerate checked-in JSON Schemas from strict Pydantic contracts."""

from pathlib import Path

from low_hanging_fruit.schemas import export_schemas


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    paths = export_schemas(root / "schemas")
    print(f"exported {len(paths)} schemas")


if __name__ == "__main__":
    main()
