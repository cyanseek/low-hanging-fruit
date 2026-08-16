from __future__ import annotations

from pathlib import Path

import pytest

from low_hanging_fruit.demo import build_demo


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def demo_bundle(tmp_path_factory: pytest.TempPathFactory, project_root: Path) -> Path:
    path = tmp_path_factory.mktemp("demo") / "中文 bundle"
    build_demo(path, project_root)
    return path
