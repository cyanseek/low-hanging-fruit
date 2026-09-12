from __future__ import annotations

import json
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


def test_invalid_json_is_not_cached_and_next_request_can_recover(tmp_path: Path) -> None:
    replies = iter(["<html>temporarily unavailable</html>", '{"ok": true}'])
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, text=next(replies))

    requester = HTTPRequester(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        cache=FileCache(tmp_path / "cache"),
        retries=0,
    )
    with pytest.raises(SourceError, match="invalid JSON"):
        requester.get_json("fixture", "https://example.invalid", params={})
    assert requester.get_json("fixture", "https://example.invalid", params={}) == {"ok": True}
    assert requester.get_json("fixture", "https://example.invalid", params={}) == {"ok": True}
    assert len(calls) == 2


def test_legacy_invalid_json_cache_is_revalidated(tmp_path: Path) -> None:
    cache = FileCache(tmp_path / "cache")
    cache.put("fixture", json.dumps(["https://example.invalid", {}], sort_keys=True), "not JSON")
    requester = HTTPRequester(
        client=httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"fresh": True}))
        ),
        cache=cache,
        retries=0,
    )
    assert requester.get_json("fixture", "https://example.invalid", params={}) == {"fresh": True}


def test_malformed_atom_degrades_without_aborting_other_sources(tmp_path: Path) -> None:
    requester = HTTPRequester(
        client=httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, text="<feed>"))
        ),
        cache=FileCache(tmp_path / "cache"),
        retries=0,
    )
    result = search_all([ArxivSource(requester)], SourceQuery("fixture"))
    assert result.records == []
    assert result.degradations == ["arxiv: arxiv returned invalid or unsafe Atom XML"]


def test_arxiv_legacy_http_locator_is_normalized_to_https(
    project_root: Path, tmp_path: Path
) -> None:
    xml = (
        (project_root / "fixtures/source-responses/arxiv.xml")
        .read_text()
        .replace("https://arxiv.org/abs/", "http://arxiv.org/abs/")
    )
    requester = HTTPRequester(
        client=httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, text=xml))),
        cache=FileCache(tmp_path / "cache"),
        retries=0,
    )
    assert (
        ArxivSource(requester).search(SourceQuery("fixture"))[0].url
        == "https://arxiv.org/abs/2601.00001v1"
    )
