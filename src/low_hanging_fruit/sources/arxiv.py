"""arXiv Atom API adapter."""

from __future__ import annotations

from typing import ClassVar
from urllib.parse import urlsplit, urlunsplit
from xml.etree.ElementTree import ParseError

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from low_hanging_fruit.models import SourceMetadata, SourceRecord
from low_hanging_fruit.sources.base import (
    HTTPRequester,
    SourceError,
    SourceQuery,
    content_hash,
    now,
    parse_datetime,
    source_id,
)


class ArxivSource:
    name = "arxiv"
    endpoint = "https://export.arxiv.org/api/query"
    namespace: ClassVar[dict[str, str]] = {"atom": "http://www.w3.org/2005/Atom"}

    def __init__(self, requester: HTTPRequester | None = None) -> None:
        self.requester = requester or HTTPRequester()

    def search(self, query: SourceQuery) -> list[SourceRecord]:
        text = self.requester.get_text(
            self.name,
            self.endpoint,
            params={"search_query": f"all:{query.text}", "start": 0, "max_results": query.limit},
        )
        try:
            root = ET.fromstring(text)
        except (ParseError, DefusedXmlException) as error:
            raise SourceError("arxiv returned invalid or unsafe Atom XML") from error
        records: list[SourceRecord] = []
        for entry in root.findall("atom:entry", self.namespace):
            url = (entry.findtext("atom:id", default="", namespaces=self.namespace)).strip()
            parsed = urlsplit(url)
            if parsed.scheme == "http" and parsed.netloc in {"arxiv.org", "export.arxiv.org"}:
                url = urlunsplit(
                    ("https", parsed.netloc, parsed.path, parsed.query, parsed.fragment)
                )
            identifier = url.rsplit("/", 1)[-1]
            title = " ".join(
                entry.findtext("atom:title", default="", namespaces=self.namespace).split()
            )
            summary = " ".join(
                entry.findtext("atom:summary", default="", namespaces=self.namespace).split()
            )
            authors = [
                author.findtext("atom:name", default="", namespaces=self.namespace).strip()
                for author in entry.findall("atom:author", self.namespace)
            ]
            raw = {"title": title, "summary": summary, "authors": authors, "url": url}
            records.append(
                SourceRecord(
                    id=source_id(self.name, identifier),
                    title=title,
                    url=url,
                    source_type=self.name,
                    authors=[author for author in authors if author],
                    published_at=parse_datetime(
                        entry.findtext("atom:published", default="", namespaces=self.namespace)
                    ),
                    retrieved_at=now(),
                    primary=True,
                    snippet=summary[:500],
                    identifier=identifier,
                    supports=[],
                    confidence=0.9,
                    content_hash=content_hash(raw),
                    metadata=[SourceMetadata(key="api", value="arXiv Atom")],
                )
            )
        return records
