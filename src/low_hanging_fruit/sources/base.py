"""Shared source protocol, HTTP behavior, and normalization."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from low_hanging_fruit.cache import FileCache
from low_hanging_fruit.config import DEFAULT_SETTINGS
from low_hanging_fruit.models import SourceRecord


@dataclass(frozen=True, slots=True)
class SourceQuery:
    text: str
    limit: int = 5

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("source query cannot be empty")
        if not 1 <= self.limit <= 50:
            raise ValueError("source query limit must be between 1 and 50")


class SourceAdapter(Protocol):
    name: str

    def search(self, query: SourceQuery) -> list[SourceRecord]: ...


class SourceError(RuntimeError):
    """A source failed after its bounded retry policy."""


class HTTPRequester:
    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        cache: FileCache | None = None,
        timeout: float = DEFAULT_SETTINGS.http_timeout_seconds,
        retries: int = 2,
    ) -> None:
        self.client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": DEFAULT_SETTINGS.user_agent},
            follow_redirects=True,
        )
        self.cache = cache or FileCache()
        self.retries = retries

    def get_text(
        self,
        namespace: str,
        url: str,
        *,
        params: dict[str, Any],
        headers: dict[str, str] | None = None,
        validate: Callable[[str], object] | None = None,
    ) -> str:
        cache_key = json.dumps([url, params], sort_keys=True, default=str)
        cached = self.cache.get(namespace, cache_key)
        if isinstance(cached, str):
            try:
                if validate is not None:
                    validate(cached)
            except ValueError:
                pass  # Retry a response cached by an older, less strict requester.
            else:
                return cached
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                response = self.client.get(url, params=params, headers=headers)
                response.raise_for_status()
                if validate is not None:
                    validate(response.text)
                self.cache.put(namespace, cache_key, response.text)
                return response.text
            except (httpx.HTTPError, OSError) as error:
                last_error = error
                if attempt < self.retries:
                    time.sleep(0.2 * (2**attempt))
        raise SourceError(
            f"{namespace} request failed after {self.retries + 1} attempts"
        ) from last_error

    def get_json(
        self,
        namespace: str,
        url: str,
        *,
        params: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> Any:
        try:
            text = self.get_text(
                namespace, url, params=params, headers=headers, validate=json.loads
            )
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise SourceError(f"{namespace} returned invalid JSON") from error


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        try:
            parsed = datetime.strptime(normalized[:10], "%Y-%m-%d").replace(tzinfo=UTC)
        except ValueError:
            return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed


def content_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def source_id(source_type: str, identifier: str) -> str:
    digest = hashlib.sha256(f"{source_type}:{identifier}".encode()).hexdigest()[:16]
    return f"{source_type}-{digest}"


def now() -> datetime:
    return datetime.now(UTC)


def deduplicate(records: list[SourceRecord]) -> list[SourceRecord]:
    result: list[SourceRecord] = []
    seen: set[str] = set()
    for record in records:
        key = record.identifier or record.url.rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            result.append(record)
    return result


@dataclass(slots=True)
class SourceSearchResult:
    records: list[SourceRecord]
    degradations: list[str]


def search_all(adapters: list[SourceAdapter], query: SourceQuery) -> SourceSearchResult:
    def search_one(adapter: SourceAdapter) -> tuple[list[SourceRecord], str | None]:
        try:
            return adapter.search(query), None
        except (SourceError, OSError, TypeError, ValueError) as error:
            return [], f"{adapter.name}: {error}"

    records: list[SourceRecord] = []
    degradations: list[str] = []
    with ThreadPoolExecutor(max_workers=min(5, max(1, len(adapters)))) as executor:
        results = executor.map(search_one, adapters)
        for found, degradation in results:
            records.extend(found)
            if degradation:
                degradations.append(degradation)
    return SourceSearchResult(deduplicate(records), degradations)
