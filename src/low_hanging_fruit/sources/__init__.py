"""Official public source adapters."""

from low_hanging_fruit.sources.arxiv import ArxivSource
from low_hanging_fruit.sources.base import HTTPRequester, SourceAdapter
from low_hanging_fruit.sources.crossref import CrossrefSource
from low_hanging_fruit.sources.github import GitHubSource
from low_hanging_fruit.sources.openalex import OpenAlexSource
from low_hanging_fruit.sources.stackexchange import StackExchangeSource


def default_adapters(requester: HTTPRequester | None = None) -> list[SourceAdapter]:
    """Return the closed, official adapter set used by live preflight grounding."""

    shared = requester or HTTPRequester()
    return [
        ArxivSource(shared),
        OpenAlexSource(shared),
        CrossrefSource(shared),
        StackExchangeSource(shared),
        GitHubSource(shared),
    ]


__all__ = [
    "ArxivSource",
    "CrossrefSource",
    "GitHubSource",
    "OpenAlexSource",
    "StackExchangeSource",
    "default_adapters",
]
