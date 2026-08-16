"""Small local JSON cache with deterministic keys."""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Any

from low_hanging_fruit.config import DEFAULT_SETTINGS


class FileCache:
    def __init__(self, root: Path | None = None, ttl_seconds: int = 86_400) -> None:
        self.root = root or DEFAULT_SETTINGS.cache_dir
        self.ttl_seconds = ttl_seconds

    @staticmethod
    def key(namespace: str, value: str) -> str:
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        return f"{namespace}-{digest}.json"

    def get(self, namespace: str, value: str) -> Any | None:
        path = self.root / self.key(namespace, value)
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if time.time() - float(payload["created_at"]) > self.ttl_seconds:
                return None
            return payload["value"]
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            return None

    def put(self, namespace: str, value: str, payload: Any) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / self.key(namespace, value)
        path.write_text(
            json.dumps({"created_at": time.time(), "value": payload}, ensure_ascii=False),
            encoding="utf-8",
        )
        return path

    def clear(self) -> int:
        if not self.root.exists():
            return 0
        count = sum(1 for path in self.root.rglob("*") if path.is_file())
        shutil.rmtree(self.root)
        return count
