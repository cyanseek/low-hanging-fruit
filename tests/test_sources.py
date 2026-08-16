from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from low_hanging_fruit.cache import FileCache
from low_hanging_fruit.sources import (
    ArxivSource,
    CrossrefSource,
    GitHubSource,
    OpenAlexSource,
    StackExchangeSource,
)
from low_hanging_fruit.sources.base import (
    HTTPRequester,
    SourceError,
    SourceQuery,
    search_all,
)


def test_all_official_adapters_parse_static_fixtures(
    project_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture_dir = project_root / "fixtures" / "source-responses"
    mapping = {
        "export.arxiv.org": ("arxiv.xml", "application/atom+xml"),
        "api.openalex.org": ("openalex.json", "application/json"),
        "api.crossref.org": ("crossref.json", "application/json"),
        "api.stackexchange.com": ("stackexchange.json", "application/json"),
        "api.github.com": ("github.json", "application/json"),
    }
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        filename, content_type = mapping[request.url.host]
        return httpx.Response(
            200,
            text=(fixture_dir / filename).read_text(encoding="utf-8"),
            headers={"content-type": content_type},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    requester = HTTPRequester(client=client, cache=FileCache(tmp_path / "cache"), retries=0)
    monkeypatch.setattr("low_hanging_fruit.sources.github._github_token", lambda: None)
    adapters = [
        ArxivSource(requester),
        OpenAlexSource(requester),
        CrossrefSource(requester),
        StackExchangeSource(requester),
        GitHubSource(requester),
    ]
    records = [adapter.search(SourceQuery("fixture", limit=1))[0] for adapter in adapters]
    assert len(records) == 5
    assert all(record.content_hash and record.retrieved_at.tzinfo for record in records)
    assert len(calls) == 5
    ArxivSource(requester).search(SourceQuery("fixture", limit=1))
    assert len(calls) == 5, "second identical request should be served from cache"


def test_one_source_failure_degrades_without_aborting() -> None:
    class FailingAdapter:
        name = "failed-fixture"

        def search(self, query: SourceQuery) -> list[object]:
            raise SourceError(f"offline for {query.text}")

    result = search_all([FailingAdapter()], SourceQuery("test"))  # type: ignore[list-item]
    assert result.records == []
    assert result.degradations == ["failed-fixture: offline for test"]


def test_http_errors_are_normalized(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, request=request)

    requester = HTTPRequester(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        cache=FileCache(tmp_path / "cache"),
        retries=0,
    )
    with pytest.raises(SourceError, match="request failed"):
        requester.get_json("fixture", "https://example.invalid", params={})
