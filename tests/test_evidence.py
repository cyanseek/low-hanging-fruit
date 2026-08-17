from __future__ import annotations

from datetime import UTC, datetime

import httpx

from low_hanging_fruit.models import Assessment, ExecutionStatus, SourceMetadata, SourceRecord
from low_hanging_fruit.verification.evidence import SourceAuditor


def _source(url: str = "https://example.org/papers/fixture-123") -> SourceRecord:
    return SourceRecord(
        id="source-1",
        title="Fixture Research Paper",
        url=url,
        source_type="test",
        authors=["Test Author"],
        published_at=None,
        retrieved_at=datetime(2026, 8, 17, tzinfo=UTC),
        primary=True,
        snippet="Fixture",
        identifier="fixture-123",
        supports=[],
        confidence=0.8,
        content_hash="0" * 64,
        metadata=[SourceMetadata(key="synthetic", value="false")],
    )


def test_source_auditor_fetches_bounded_public_https_snapshot() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            headers={"content-type": "text/html", "content-length": "80"},
            content=b"fixture-123 Fixture Research Paper" + b"x" * 48,
        )

    auditor = SourceAuditor(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        resolver=lambda _host, _port: ["93.184.216.34"],
        max_bytes=32,
    )
    snapshot = auditor.audit_one(_source())
    assert snapshot.execution_status is ExecutionStatus.COMPLETED
    assert snapshot.safe_url is Assessment.PASSED
    assert snapshot.reachable is Assessment.PASSED
    assert snapshot.locator_match is Assessment.PASSED
    assert snapshot.content_length == 32
    assert snapshot.content_hash is not None
    assert seen[0].headers["range"] == "bytes=0-31"


def test_source_auditor_rejects_local_scheme_without_request() -> None:
    called = False

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200)

    auditor = SourceAuditor(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        resolver=lambda _host, _port: ["93.184.216.34"],
    )
    snapshot = auditor.audit_one(_source("file:///etc/passwd"))
    assert snapshot.execution_status is ExecutionStatus.FAILED
    assert snapshot.safe_url is Assessment.FAILED
    assert called is False


def test_source_auditor_revalidates_redirect_destination() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "example.org":
            return httpx.Response(302, headers={"location": "https://127.0.0.1/private"})
        raise AssertionError("private redirect must be rejected before requesting it")

    auditor = SourceAuditor(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        resolver=lambda host, _port: ["127.0.0.1"] if host == "127.0.0.1" else ["93.184.216.34"],
    )
    snapshot = auditor.audit_one(_source())
    assert snapshot.execution_status is ExecutionStatus.FAILED
    assert snapshot.safe_url is Assessment.FAILED
    assert "non-public address" in snapshot.errors[0]


def test_source_auditor_does_not_mark_unresolved_host_safe() -> None:
    auditor = SourceAuditor(resolver=lambda _host, _port: [])
    snapshot = auditor.audit_one(_source())
    assert snapshot.execution_status is ExecutionStatus.FAILED
    assert snapshot.safe_url is Assessment.UNKNOWN
