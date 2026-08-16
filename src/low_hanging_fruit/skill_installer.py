"""Conservative, manifest-owned user Skill installation."""

from __future__ import annotations

import hashlib
import json
from contextlib import suppress
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

from low_hanging_fruit import __version__
from low_hanging_fruit.config import DEFAULT_SETTINGS

MANIFEST_NAME = ".low-hanging-fruit-manifest.json"


class SkillInstallError(RuntimeError):
    """A conservative Skill install or uninstall could not proceed."""


@dataclass(frozen=True, slots=True)
class SkillStatus:
    installed: bool
    current: bool
    path: Path
    version: str | None
    changed_files: tuple[str, ...] = ()


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _walk(root: Traversable, prefix: Path = Path()) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for child in root.iterdir():
        relative = prefix / child.name
        if child.is_dir():
            result.update(_walk(child, relative))
        elif child.name != MANIFEST_NAME:
            result[relative.as_posix()] = child.read_bytes()
    return result


def bundled_files() -> dict[str, bytes]:
    return _walk(files("low_hanging_fruit").joinpath("bundled_skill"))


def _read_manifest(target: Path) -> dict[str, object] | None:
    path = target / MANIFEST_NAME
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def skill_status(target: Path | None = None) -> SkillStatus:
    destination = target or DEFAULT_SETTINGS.user_skill_dir
    manifest = _read_manifest(destination)
    if manifest is None:
        return SkillStatus(False, False, destination, None)
    expected = bundled_files()
    changed: list[str] = []
    for relative, content in expected.items():
        path = destination / relative
        if not path.is_file() or _sha256(path.read_bytes()) != _sha256(content):
            changed.append(relative)
    recorded = manifest.get("files")
    if isinstance(recorded, dict):
        changed.extend(str(name) for name in recorded if name not in expected)
    return SkillStatus(
        installed=True,
        current=not changed and manifest.get("version") == __version__,
        path=destination,
        version=str(manifest.get("version")) if manifest.get("version") else None,
        changed_files=tuple(sorted(set(changed))),
    )


def install_skill(target: Path | None = None, *, force: bool = False) -> SkillStatus:
    destination = target or DEFAULT_SETTINGS.user_skill_dir
    incoming = bundled_files()
    previous = _read_manifest(destination) or {}
    previous_files = previous.get("files") if isinstance(previous.get("files"), dict) else {}
    assert isinstance(previous_files, dict)

    conflicts: list[str] = []
    for relative, content in incoming.items():
        path = destination / relative
        if not path.exists() or _sha256(path.read_bytes()) == _sha256(content):
            continue
        old_hash = previous_files.get(relative)
        if old_hash is None or _sha256(path.read_bytes()) != old_hash:
            conflicts.append(relative)
    if conflicts and not force:
        joined = ", ".join(sorted(conflicts))
        raise SkillInstallError(
            f"refusing to overwrite modified or unmanaged Skill files: {joined}"
        )

    destination.mkdir(parents=True, exist_ok=True)
    for relative, content in incoming.items():
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)

    stale = set(str(name) for name in previous_files) - set(incoming)
    for relative in stale:
        path = destination / relative
        if path.is_file() and (force or _sha256(path.read_bytes()) == previous_files[relative]):
            path.unlink()

    manifest = {
        "managed_by": "low-hanging-fruit",
        "version": __version__,
        "files": {relative: _sha256(content) for relative, content in sorted(incoming.items())},
    }
    (destination / MANIFEST_NAME).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return skill_status(destination)


def uninstall_skill(target: Path | None = None, *, force: bool = False) -> tuple[str, ...]:
    destination = target or DEFAULT_SETTINGS.user_skill_dir
    manifest = _read_manifest(destination)
    if manifest is None:
        return ()
    recorded = manifest.get("files")
    if not isinstance(recorded, dict):
        raise SkillInstallError("installed Skill manifest is invalid")
    retained: dict[str, str] = {}
    removed: list[str] = []
    for relative, expected_hash in recorded.items():
        path = destination / str(relative)
        if not path.is_file():
            continue
        if force or _sha256(path.read_bytes()) == expected_hash:
            path.unlink()
            removed.append(str(relative))
        else:
            retained[str(relative)] = str(expected_hash)
    manifest_path = destination / MANIFEST_NAME
    if retained:
        updated = {**manifest, "files": retained}
        manifest_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    else:
        manifest_path.unlink(missing_ok=True)
    for directory in sorted(
        (path for path in destination.rglob("*") if path.is_dir()),
        key=lambda path: len(path.parts),
        reverse=True,
    ):
        with suppress(OSError):
            directory.rmdir()
    with suppress(OSError):
        destination.rmdir()
    return tuple(sorted(removed))
