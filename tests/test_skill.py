from __future__ import annotations

from pathlib import Path

import pytest

from low_hanging_fruit.skill_installer import (
    SkillInstallError,
    install_skill,
    skill_status,
    uninstall_skill,
)


def test_skill_install_is_idempotent(tmp_path: Path) -> None:
    target = tmp_path / "Codex Home" / "skills" / "low-hanging-fruit"
    first = install_skill(target)
    second = install_skill(target)
    assert first.current and second.current
    assert skill_status(target).current
    assert (target / "SKILL.md").is_file()


def test_install_refuses_modified_file_without_force(tmp_path: Path) -> None:
    target = tmp_path / "skill"
    install_skill(target)
    (target / "SKILL.md").write_text("user modification\n", encoding="utf-8")
    with pytest.raises(SkillInstallError, match="refusing to overwrite"):
        install_skill(target)
    assert (target / "SKILL.md").read_text(encoding="utf-8") == "user modification\n"
    assert install_skill(target, force=True).current


def test_uninstall_preserves_unmanaged_files(tmp_path: Path) -> None:
    target = tmp_path / "skill"
    install_skill(target)
    unrelated = target / "my-notes.txt"
    unrelated.write_text("keep me\n", encoding="utf-8")
    removed = uninstall_skill(target)
    assert removed
    assert unrelated.read_text(encoding="utf-8") == "keep me\n"
