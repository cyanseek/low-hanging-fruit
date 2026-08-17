"""Independent, SSRF-hardened source locator auditing."""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

import httpx

from low_hanging_fruit.config import DEFAULT_SETTINGS
from low_hanging_fruit.models import (
    AgentOutput,
    Assessment,
    ExecutionStatus,
    SourceRecord,
    SourceSnapshot,
    VerificationRecord,
    VerificationStatus,
)
from low_hanging_fruit.runs import sha256_bytes, stable_json_bytes, utc_now

HostResolver = Callable[[str, int], list[str]]


def _resolve_host(host: str, port: int) -> list[str]:
    addresses = {
        str(item[4][0])
        for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        if item[4]
    }
    return sorted(addresses)


class UnsafeSourceURL(ValueError):
    """A source locator could reach a local or otherwise disallowed address."""


class SourceResolutionError(OSError):
    """A source host could not be classified as public or private."""


class SourceAuditor:
    """Fetch bounded source snapshots without executing or trusting their contents."""

    name = "source-refetch/bounded-v1"

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        resolver: HostResolver = _resolve_host,
        max_bytes: int = 1_048_576,
        max_redirects: int = 3,
    ) -> None:
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        if max_redirects < 0:
            raise ValueError("max_redirects cannot be negative")
        self.client = client or httpx.Client(
            timeout=DEFAULT_SETTINGS.http_timeout_seconds,
            headers={"User-Agent": DEFAULT_SETTINGS.user_agent},
            follow_redirects=False,
        )
        self.resolver = resolver
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects

    def audit(self, sources: list[SourceRecord]) -> list[SourceSnapshot]:
        if not sources:
            return []
        with ThreadPoolExecutor(max_workers=min(5, len(sources))) as executor:
            return list(executor.map(self.audit_one, sources))

    def audit_one(self, source: SourceRecord) -> SourceSnapshot:
        if _is_trusted_synthetic(source):
            return SourceSnapshot(
                source_id=source.id,
                original_url=source.url,
                final_url=source.url,
                retrieved_at=utc_now(),
                execution_status=ExecutionStatus.SKIPPED,
                trusted_fixture=True,
                safe_url=Assessment.PASSED,
                reachable=Assessment.NOT_APPLICABLE,
                locator_match=Assessment.PASSED,
                content_hash=source.content_hash,
                checks=["source is explicitly labelled as a trusted synthetic fixture"],
                conclusion="Trusted synthetic fixture recorded without network access.",
            )

        current_url = source.url
        checks: list[str] = []
        try:
            for redirect_index in range(self.max_redirects + 1):
                self._validate_public_url(current_url)
                checks.append(f"public HTTPS locator accepted: {current_url}")
                with self.client.stream(
                    "GET",
                    current_url,
                    headers={"Accept": "*/*", "Range": f"bytes=0-{self.max_bytes - 1}"},
                ) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise httpx.HTTPError("redirect omitted Location header")
                        if redirect_index >= self.max_redirects:
                            raise httpx.TooManyRedirects("source exceeded redirect limit")
                        current_url = urljoin(current_url, location)
                        continue
                    response.raise_for_status()
                    body, truncated = self._read_bounded(response)
                    if truncated:
                        checks.append(f"snapshot truncated safely at {self.max_bytes} bytes")
                    content_type = response.headers.get("content-type")
                    match = _locator_match(source, current_url, body)
                    checks.append(f"locator identity check: {match.value}")
                    return SourceSnapshot(
                        source_id=source.id,
                        original_url=source.url,
                        final_url=current_url,
                        retrieved_at=utc_now(),
                        execution_status=ExecutionStatus.COMPLETED,
                        safe_url=Assessment.PASSED,
                        reachable=Assessment.PASSED,
                        locator_match=match,
                        http_status=response.status_code,
                        content_type=content_type,
                        content_length=len(body),
                        content_hash=sha256_bytes(body),
                        checks=checks,
                        conclusion=(
                            "Source locator was independently retrieved with bounded content; "
                            "semantic claim support remains unverified."
                        ),
                    )
            raise httpx.TooManyRedirects("source exceeded redirect limit")
        except UnsafeSourceURL as error:
            return _failed_snapshot(source, checks, str(error), safe_url=Assessment.FAILED)
        except SourceResolutionError as error:
            return _failed_snapshot(source, checks, str(error), safe_url=Assessment.UNKNOWN)
        except (httpx.HTTPError, OSError, UnicodeError, ValueError) as error:
            return _failed_snapshot(source, checks, str(error), safe_url=Assessment.PASSED)

    def _validate_public_url(self, url: str) -> None:
        parsed = urlsplit(url)
        if parsed.scheme != "https":
            raise UnsafeSourceURL("only HTTPS source locators are eligible for live audit")
        if not parsed.hostname or parsed.username or parsed.password:
            raise UnsafeSourceURL("source locator must have a host and no embedded credentials")
        port = parsed.port or 443
        try:
            addresses = self.resolver(parsed.hostname, port)
        except OSError as error:
            raise SourceResolutionError(
                f"source host could not be resolved: {parsed.hostname}"
            ) from error
        if not addresses:
            raise SourceResolutionError(f"source host resolved to no addresses: {parsed.hostname}")
        for address in addresses:
            try:
                parsed_address = ipaddress.ip_address(address)
            except ValueError as error:
                raise UnsafeSourceURL(
                    f"source host returned an invalid address: {address}"
                ) from error
            if not parsed_address.is_global:
                raise UnsafeSourceURL(
                    f"source host resolves to a non-public address: {parsed_address.compressed}"
                )

    def _read_bounded(self, response: httpx.Response) -> tuple[bytes, bool]:
        chunks: list[bytes] = []
        total = 0
        truncated = False
        for chunk in response.iter_bytes():
            remaining = self.max_bytes - total
            if remaining <= 0:
                truncated = True
                break
            chunks.append(chunk[:remaining])
            total += min(len(chunk), remaining)
            if len(chunk) > remaining:
                truncated = True
                break
        declared = response.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > total:
            truncated = True
        return b"".join(chunks), truncated


def evidence_records(
    output: AgentOutput, snapshots: list[SourceSnapshot]
) -> list[VerificationRecord]:
    by_source = {snapshot.source_id: snapshot for snapshot in snapshots}
    by_record = {source.id: source for source in output.sources}
    records: list[VerificationRecord] = []
    for opportunity in output.opportunities:
        relevant = [
            by_source[source_id] for source_id in opportunity.source_ids if source_id in by_source
        ]
        completed = sum(
            snapshot.execution_status is ExecutionStatus.COMPLETED or snapshot.trusted_fixture
            for snapshot in relevant
        )
        all_covered = bool(opportunity.source_ids) and completed == len(opportunity.source_ids)
        checks = [
            f"referenced sources: {len(opportunity.source_ids)}",
            f"independently retrieved or trusted fixtures: {completed}",
            "retrieval does not establish semantic claim support",
        ]
        status = VerificationStatus.SANITY_CHECKED if all_covered else VerificationStatus.UNVERIFIED
        conclusion = (
            "Every referenced source locator was independently retrieved or explicitly marked "
            "as a trusted fixture; claim support still requires semantic review."
            if all_covered
            else "Independent source coverage is incomplete; research claims remain unverified."
        )
        inputs = [
            by_record[source_id].model_dump(mode="json")
            for source_id in opportunity.source_ids
            if source_id in by_record
        ]
        records.append(
            VerificationRecord(
                id=f"audit-sources-{opportunity.id}",
                opportunity_id=opportunity.id,
                correctness=Assessment.UNKNOWN,
                statement_match=Assessment.UNKNOWN,
                novelty=Assessment.PENDING,
                verifier=SourceAuditor.name,
                input_hash=sha256_bytes(stable_json_bytes(inputs)),
                output_hash=sha256_bytes(
                    stable_json_bytes([item.model_dump(mode="json") for item in relevant])
                ),
                execution_status=ExecutionStatus.COMPLETED,
                status=status,
                conclusion=conclusion,
                checks=checks,
                limitations=[
                    "Safe retrieval and locator matching do not verify the cited statement, "
                    "research correctness, or novelty."
                ],
                verified_at=utc_now(),
                independent_of_generation=True,
            )
        )
    return records


def _failed_snapshot(
    source: SourceRecord,
    checks: list[str],
    error: str,
    *,
    safe_url: Assessment,
) -> SourceSnapshot:
    return SourceSnapshot(
        source_id=source.id,
        original_url=source.url,
        final_url=None,
        retrieved_at=utc_now(),
        execution_status=ExecutionStatus.FAILED,
        safe_url=safe_url,
        reachable=Assessment.FAILED,
        locator_match=Assessment.UNKNOWN,
        checks=checks,
        errors=[error],
        conclusion="Source locator could not be independently retrieved safely.",
    )


def _is_trusted_synthetic(source: SourceRecord) -> bool:
    labelled = any(
        item.key.lower() == "synthetic" and item.value.lower() == "true" for item in source.metadata
    )
    return labelled and urlsplit(source.url).scheme == "synthetic"


def _locator_match(source: SourceRecord, final_url: str, body: bytes) -> Assessment:
    haystack = f"{final_url}\n{body[:262_144].decode('utf-8', errors='ignore')}".casefold()
    if source.identifier and source.identifier.casefold() in haystack:
        return Assessment.PASSED
    tokens = [token.casefold() for token in source.title.split() if len(token) >= 5]
    if tokens and sum(token in haystack for token in tokens) >= min(2, len(tokens)):
        return Assessment.PASSED
    return Assessment.UNKNOWN
