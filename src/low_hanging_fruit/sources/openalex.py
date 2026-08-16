"""OpenAlex official API adapter."""

from __future__ import annotations

from low_hanging_fruit.models import SourceMetadata, SourceRecord
from low_hanging_fruit.sources.base import (
    HTTPRequester,
    SourceQuery,
    content_hash,
    now,
    parse_datetime,
    source_id,
)


class OpenAlexSource:
    name = "openalex"
    endpoint = "https://api.openalex.org/works"

    def __init__(self, requester: HTTPRequester | None = None) -> None:
        self.requester = requester or HTTPRequester()

    def search(self, query: SourceQuery) -> list[SourceRecord]:
        payload = self.requester.get_json(
            self.name, self.endpoint, params={"search": query.text, "per-page": query.limit}
        )
        records: list[SourceRecord] = []
        for item in payload.get("results", []):
            item = dict(item)
            identifier = str(item.get("id", "")).rsplit("/", 1)[-1]
            primary_location = item.get("primary_location") or {}
            url = primary_location.get("landing_page_url") or item.get("doi") or item.get("id")
            authors = [
                authorship.get("author", {}).get("display_name", "")
                for authorship in item.get("authorships", [])
            ]
            records.append(
                SourceRecord(
                    id=source_id(self.name, identifier),
                    title=item.get("display_name") or "Untitled work",
                    url=str(url),
                    source_type=self.name,
                    authors=[str(author) for author in authors if author],
                    published_at=parse_datetime(item.get("publication_date")),
                    retrieved_at=now(),
                    primary=bool(item.get("doi")),
                    snippet=_abstract(item.get("abstract_inverted_index")),
                    identifier=identifier,
                    supports=[],
                    confidence=0.85,
                    content_hash=content_hash(item),
                    metadata=[
                        SourceMetadata(
                            key="cited_by_count", value=str(item.get("cited_by_count") or 0)
                        )
                    ],
                )
            )
        return records


def _abstract(index: dict[str, list[int]] | None) -> str:
    if not index:
        return ""
    positioned: list[tuple[int, str]] = []
    for word, positions in index.items():
        positioned.extend((position, word) for position in positions)
    return " ".join(word for _, word in sorted(positioned))[:500]
