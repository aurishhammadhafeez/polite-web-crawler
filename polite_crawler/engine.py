from __future__ import annotations

import asyncio
from dataclasses import dataclass
import time
from typing import Awaitable, Callable, Iterable
from urllib.parse import urlsplit

from .links import extract_links
from .models import CrawlPolicy, CrawlRequest, CrawlResult, FetchResponse, canonical_url
from .policy import BackoffPolicy, RETRYABLE_STATUSES

Fetcher = Callable[[str], Awaitable[FetchResponse]]
LinkExtractor = Callable[[str, str], list[str]]


@dataclass(slots=True)
class _HostLimiter:
    semaphore: asyncio.Semaphore
    delay: float
    next_allowed_at: float = 0.0
    lock: asyncio.Lock | None = None

    def __post_init__(self) -> None:
        self.lock = asyncio.Lock()

    async def wait_for_slot(self) -> None:
        assert self.lock is not None
        async with self.lock:
            now = time.monotonic()
            wait = max(0.0, self.next_allowed_at - now)
            if wait:
                await asyncio.sleep(wait)
            self.next_allowed_at = time.monotonic() + self.delay


class CrawlEngine:
    """Bounded breadth-first crawl orchestration with replaceable HTTP I/O."""

    def __init__(
        self,
        fetcher: Fetcher,
        policy: CrawlPolicy | None = None,
        backoff: BackoffPolicy | None = None,
        link_extractor: LinkExtractor = extract_links,
    ) -> None:
        self.fetcher = fetcher
        self.policy = policy or CrawlPolicy()
        self.backoff = backoff or BackoffPolicy()
        self.link_extractor = link_extractor
        self._limiters: dict[str, _HostLimiter] = {}

    def _is_allowed(self, url: str) -> bool:
        hostname = (urlsplit(url).hostname or "").lower()
        return not self.policy.allowed_domains or hostname in self.policy.allowed_domains

    def _limiter_for(self, url: str) -> _HostLimiter:
        host = (urlsplit(url).hostname or "").lower()
        if host not in self._limiters:
            self._limiters[host] = _HostLimiter(
                semaphore=asyncio.Semaphore(self.policy.host_concurrency),
                delay=self.policy.per_host_delay,
            )
        return self._limiters[host]

    async def _fetch_with_retries(self, request: CrawlRequest) -> CrawlResult:
        limiter = self._limiter_for(request.url)
        started = time.perf_counter()
        last_error: str | None = None

        for attempt in range(1, self.backoff.max_attempts + 1):
            try:
                async with limiter.semaphore:
                    await limiter.wait_for_slot()
                    response = await self.fetcher(request.url)
            except Exception as exc:  # network adapters should not kill the crawl
                last_error = f"{type(exc).__name__}: {exc}"
                response = None
            if response is not None:
                if response.status not in RETRYABLE_STATUSES or attempt == self.backoff.max_attempts:
                    content_type = next(
                        (value for key, value in response.headers.items() if key.lower() == "content-type"),
                        None,
                    )
                    return CrawlResult(
                        url=request.url,
                        status=response.status,
                        content_type=content_type,
                        body=response.body,
                        elapsed_ms=round((time.perf_counter() - started) * 1000),
                        attempts=attempt,
                        depth=request.depth,
                        discovered_from=request.discovered_from,
                    )
                retry_after = next(
                    (value for key, value in response.headers.items() if key.lower() == "retry-after"),
                    None,
                )
            else:
                retry_after = None

            if attempt < self.backoff.max_attempts:
                await asyncio.sleep(self.backoff.delay(attempt - 1, retry_after))

        return CrawlResult(
            url=request.url,
            status=0,
            content_type=None,
            body="",
            elapsed_ms=round((time.perf_counter() - started) * 1000),
            attempts=self.backoff.max_attempts,
            depth=request.depth,
            discovered_from=request.discovered_from,
            error=last_error or "retry_exhausted",
        )

    async def crawl(self, seeds: Iterable[str]) -> list[CrawlResult]:
        queue: asyncio.Queue[CrawlRequest] = asyncio.Queue()
        seen: set[str] = set()
        results: list[CrawlResult] = []

        def enqueue(request: CrawlRequest) -> None:
            normalized = canonical_url(request.url)
            if len(seen) >= self.policy.max_pages or normalized in seen or not self._is_allowed(normalized):
                return
            seen.add(normalized)
            queue.put_nowait(
                CrawlRequest(normalized, request.depth, request.discovered_from)
            )

        for seed in seeds:
            enqueue(CrawlRequest(seed))

        async def worker() -> None:
            while True:
                request = await queue.get()
                try:
                    result = await self._fetch_with_retries(request)
                    results.append(result)
                    if result.status == 200 and request.depth < self.policy.max_depth:
                        for link in self.link_extractor(result.body, result.url):
                            enqueue(CrawlRequest(link, request.depth + 1, request.url))
                finally:
                    queue.task_done()

        workers = [asyncio.create_task(worker()) for _ in range(max(1, self.policy.workers))]
        await queue.join()
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        return results
