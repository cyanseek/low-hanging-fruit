"""Official public source adapters."""

from low_hanging_fruit.sources.arxiv import ArxivSource
from low_hanging_fruit.sources.crossref import CrossrefSource
from low_hanging_fruit.sources.github import GitHubSource
from low_hanging_fruit.sources.openalex import OpenAlexSource
from low_hanging_fruit.sources.stackexchange import StackExchangeSource

__all__ = [
    "ArxivSource",
    "CrossrefSource",
    "GitHubSource",
    "OpenAlexSource",
    "StackExchangeSource",
]
