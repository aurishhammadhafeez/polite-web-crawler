from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urldefrag, urlsplit, urlunsplit


@dataclass(frozen=True, slots=True)
class FetchResponse:
    status: int
    headers: dict[str, str]
    body: str = ""


@dataclass(frozen=True, slots=True)
class CrawlRequest:
    url: str
    depth: int = 0
    discovered_from: str | None = None


@dataclass(frozen=True, slots=True)
class CrawlResult:
    url: str
    status: int
    content_type: str | None
    body: str
    elapsed_ms: int
    attempts: int
    depth: int
    discovered_from: str | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class CrawlPolicy:
    allowed_domains: frozenset[str] = frozenset()
    max_depth: int = 1
    max_pages: int = 100
    workers: int = 8
    host_concurrency: int = 2
    per_host_delay: float = 0.25


def canonical_url(url: str) -> str:
    """Remove fragments and normalize an empty path for stable fingerprints."""

    without_fragment, _ = urldefrag(url.strip())
    parts = urlsplit(without_fragment)
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, ""))
