from __future__ import annotations

from pathlib import Path

from low_hanging_fruit.schemas import SCHEMA_MODELS, export_schemas


def test_checked_in_schemas_match_models(project_root: Path, tmp_path: Path) -> None:
    exported = export_schemas(tmp_path)
    assert len(exported) == len(SCHEMA_MODELS)
    for path in exported:
        assert path.read_bytes() == (project_root / "schemas" / path.name).read_bytes()
