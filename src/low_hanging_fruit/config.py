"""Configuration and filesystem boundaries."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from platformdirs import user_cache_path


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings with local-first defaults."""

    timeout_seconds: float = 900.0
    http_timeout_seconds: float = 15.0
    user_agent: str = "low-hanging-fruit/0.1 (+https://github.com/cyanseek/low-hanging-fruit)"

    @property
    def cache_dir(self) -> Path:
        override = os.environ.get("LHF_CACHE_DIR")
        return Path(override).expanduser() if override else user_cache_path("low-hanging-fruit")

    @property
    def codex_home(self) -> Path:
        override = os.environ.get("CODEX_HOME")
        return Path(override).expanduser() if override else Path.home() / ".codex"

    @property
    def user_skill_dir(self) -> Path:
        return self.codex_home / "skills" / "low-hanging-fruit"


DEFAULT_SETTINGS = Settings()
