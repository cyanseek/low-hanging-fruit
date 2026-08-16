"""GitHub Search API adapter with optional gh/token authentication."""

from __future__ import annotations

import os
import shutil
import subprocess

from low_hanging_fruit.models import SourceMetadata, SourceRecord
from low_hanging_fruit.sources.base import (
    HTTPRequester,
    SourceQuery,
    content_hash,
    now,
    parse_datetime,
    source_id,
)


class GitHubSource:
    name = "github"
    endpoint = "https://api.github.com/search/repositories"

    def __init__(self, requester: HTTPRequester | None = None) -> None:
        self.requester = requester or HTTPRequester()

    def search(self, query: SourceQuery) -> list[SourceRecord]:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        token = _github_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        payload = self.requester.get_json(
            self.name,
            self.endpoint,
            params={"q": query.text, "per_page": query.limit, "sort": "updated"},
            headers=headers,
        )
        records: list[SourceRecord] = []
        for item in payload.get("items", []):
            identifier = str(item.get("full_name"))
            records.append(
                SourceRecord(
                    id=source_id(self.name, identifier),
                    title=identifier,
                    url=str(item.get("html_url")),
                    source_type=self.name,
                    authors=[str((item.get("owner") or {}).get("login"))],
                    published_at=parse_datetime(item.get("created_at")),
                    retrieved_at=now(),
                    primary=True,
                    snippet=str(item.get("description") or "")[:500],
                    identifier=identifier,
                    supports=[],
                    confidence=0.8,
                    content_hash=content_hash(item),
                    metadata=[
                        SourceMetadata(key="stars", value=str(item.get("stargazers_count") or 0)),
                        SourceMetadata(key="updated_at", value=str(item.get("updated_at") or "")),
                        SourceMetadata(key="authenticated", value=str(bool(token)).lower()),
                    ],
                )
            )
        return records


def _github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    executable = shutil.which("gh")
    if executable is None:
        return None
    try:
        result = subprocess.run(  # noqa: S603 - resolved trusted gh executable, fixed arguments
            [executable, "auth", "token"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None
