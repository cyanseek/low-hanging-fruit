"""Run directory lifecycle and content hashing."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import unicodedata
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from low_hanging_fruit import __version__
from low_hanging_fruit.models import RunManifest, VerificationRecord, WorkMode, verification_counts

RUN_ARTIFACTS = (
    "report.md",
    "report.html",
    "opportunities.json",
    "sources.json",
    "source-snapshots.json",
    "campaign.zh-CN.md",
    "campaign.en.md",
    "pilot.md",
    "verification-plan.md",
    "verification-records.json",
    "agent-output.json",
    "codex-last-message.md",
    "codex-stderr.log",
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def slugify(value: str, max_length: int = 48) -> str:
    normalized = unicodedata.normalize("NFKC", value).strip().lower()
    slug = re.sub(r"[^\w\u3400-\u9fff]+", "-", normalized, flags=re.UNICODE).strip("-_")
    return slug[:max_length].rstrip("-_") or "research-run"


def create_run_dir(base: Path, query: str, *, exact: bool = False) -> Path:
    if exact:
        run_dir = base
    else:
        stamp = utc_now().strftime("%Y%m%d-%H%M%S")
        run_dir = base / f"{stamp}-{slugify(query)}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def stable_json_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(_jsonable(value), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return value


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def current_git_commit(workspace: Path) -> str | None:
    executable = shutil.which("git")
    if executable is None:
        return None
    result = subprocess.run(  # noqa: S603 - resolved trusted git executable, fixed arguments
        [executable, "rev-parse", "HEAD"],
        cwd=workspace,
        text=True,
        capture_output=True,
        check=False,
        timeout=5,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def initial_manifest(
    *,
    query: str,
    modes: list[WorkMode],
    language: str,
    workspace: Path,
    command_arguments: list[str] | None = None,
    codex_version: str | None = None,
) -> RunManifest:
    return RunManifest(
        query=query,
        modes=modes,
        language=language,
        created_at=utc_now(),
        project_version=__version__,
        codex_version=codex_version,
        git_commit=current_git_commit(workspace),
        command_arguments=command_arguments or [],
        skill_version=__version__,
        source_count=0,
    )


def artifact_hashes(run_dir: Path, names: Iterable[str] | None = None) -> dict[str, str]:
    candidates = (
        names
        if names is not None
        else (
            path.name
            for path in run_dir.iterdir()
            if path.is_file() and path.name != "run-manifest.json"
        )
    )
    return {
        name: sha256_file(run_dir / name)
        for name in sorted(candidates)
        if (run_dir / name).is_file()
    }


def finalize_manifest(
    run_dir: Path,
    manifest: RunManifest,
    *,
    source_count: int,
    verification_records: list[VerificationRecord],
    degradations: list[str] | None = None,
) -> RunManifest:
    updated = manifest.model_copy(
        update={
            "artifact_files": artifact_hashes(run_dir),
            "source_count": source_count,
            "verification_results": verification_counts(verification_records),
            "errors_and_degradations": degradations or [],
        }
    )
    write_json(run_dir / "run-manifest.json", updated)
    return updated


def validate_manifest_hashes(run_dir: Path, manifest: RunManifest) -> list[str]:
    errors: list[str] = []
    for name, expected in manifest.artifact_files.items():
        path = run_dir / name
        if not path.is_file():
            errors.append(f"missing artifact: {name}")
        elif sha256_file(path) != expected:
            errors.append(f"hash mismatch: {name}")
    return errors
