"""Stack Exchange API adapter, including MathOverflow."""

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


class StackExchangeSource:
    name = "stackexchange"
    endpoint = "https://api.stackexchange.com/2.3/search/advanced"

    def __init__(self, requester: HTTPRequester | None = None, site: str = "mathoverflow") -> None:
        self.requester = requester or HTTPRequester()
        self.site = site

    def search(self, query: SourceQuery) -> list[SourceRecord]:
        payload = self.requester.get_json(
            self.name,
            self.endpoint,
            params={
                "q": query.text,
                "site": self.site,
                "pagesize": query.limit,
                "order": "desc",
                "sort": "relevance",
            },
        )
        records: list[SourceRecord] = []
        for item in payload.get("items", []):
            identifier = str(item.get("question_id"))
            owner = item.get("owner") or {}
            records.append(
                SourceRecord(
                    id=source_id(self.name, f"{self.site}:{identifier}"),
                    title=str(item.get("title") or "Untitled question"),
                    url=str(item.get("link")),
                    source_type=f"{self.name}:{self.site}",
                    authors=[str(owner.get("display_name"))] if owner.get("display_name") else [],
                    published_at=datetime.fromtimestamp(int(item.get("creation_date", 0)), tz=UTC),
                    retrieved_at=now(),
                    primary=False,
                    snippet="Community discussion; verify open/solved status against primary sources.",
                    identifier=identifier,
                    supports=[],
                    confidence=0.55,
                    content_hash=content_hash(item),
                    metadata=[
                        SourceMetadata(key="score", value=str(item.get("score") or 0)),
                        SourceMetadata(
                            key="answer_count", value=str(item.get("answer_count") or 0)
                        ),
                        SourceMetadata(
                            key="is_answered",
                            value=str(bool(item.get("is_answered"))).lower(),
                        ),
                    ],
                )
            )
        return records
