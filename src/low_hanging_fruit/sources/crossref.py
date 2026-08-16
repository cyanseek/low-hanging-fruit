"""Crossref REST API adapter."""

from __future__ import annotations

from datetime import UTC, datetime

from low_hanging_fruit.models import SourceMetadata, SourceRecord
from low_hanging_fruit.sources.base import (
    HTTPRequester,
    SourceQuery,
    content_hash,
    now,
    source_id,
)


class CrossrefSource:
    name = "crossref"
    endpoint = "https://api.crossref.org/works"

    def __init__(self, requester: HTTPRequester | None = None) -> None:
        self.requester = requester or HTTPRequester()

    def search(self, query: SourceQuery) -> list[SourceRecord]:
        payload = self.requester.get_json(
            self.name, self.endpoint, params={"query": query.text, "rows": query.limit}
        )
        records: list[SourceRecord] = []
        for item in payload.get("message", {}).get("items", []):
            identifier = str(item.get("DOI") or item.get("URL"))
            title_values = item.get("title") or ["Untitled work"]
            authors = [
                " ".join(part for part in [author.get("given"), author.get("family")] if part)
                for author in item.get("author", [])
            ]
            records.append(
                SourceRecord(
                    id=source_id(self.name, identifier),
                    title=str(title_values[0]),
                    url=str(item.get("URL") or f"https://doi.org/{identifier}"),
                    source_type=self.name,
                    authors=authors,
                    published_at=_crossref_date(item),
                    retrieved_at=now(),
                    primary=True,
                    snippet=str(item.get("abstract", ""))[:500],
                    identifier=identifier,
                    supports=[],
                    confidence=0.9,
                    content_hash=content_hash(item),
                    metadata=[
                        SourceMetadata(key="type", value=str(item.get("type") or "")),
                        SourceMetadata(key="publisher", value=str(item.get("publisher") or "")),
                    ],
                )
            )
        return records


def _crossref_date(item: dict[str, object]) -> datetime | None:
    for key in ("published-print", "published-online", "created"):
        container = item.get(key)
        if not isinstance(container, dict):
            continue
        parts = container.get("date-parts")
        if isinstance(parts, list) and parts and isinstance(parts[0], list):
            values = [int(value) for value in parts[0]]
            values += [1] * (3 - len(values))
            return datetime(values[0], values[1], values[2], tzinfo=UTC)
    return None
