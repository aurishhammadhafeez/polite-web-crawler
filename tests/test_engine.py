import asyncio

from polite_crawler.engine import CrawlEngine
from polite_crawler.models import CrawlPolicy, FetchResponse
from polite_crawler.policy import BackoffPolicy


def test_engine_retries_transient_status_and_discovers_same_domain_links():
    calls: dict[str, int] = {}

    async def fetcher(url: str) -> FetchResponse:
        calls[url] = calls.get(url, 0) + 1
        if url == "https://example.test/" and calls[url] == 1:
            return FetchResponse(503, {"Retry-After": "0"})
        if url == "https://example.test/":
            return FetchResponse(
                200,
                {"Content-Type": "text/html"},
                "<a href='/child'>child</a><a href='https://outside.test/no'>outside</a>",
            )
        return FetchResponse(200, {"Content-Type": "text/html"}, "<p>done</p>")

    engine = CrawlEngine(
        fetcher,
        policy=CrawlPolicy(
            allowed_domains=frozenset({"example.test"}),
            max_depth=1,
            max_pages=5,
            workers=2,
            host_concurrency=1,
            per_host_delay=0,
        ),
        backoff=BackoffPolicy(max_attempts=2, base_delay=0, jitter=0),
    )

    results = asyncio.run(engine.crawl(["https://example.test/#top"]))
    by_url = {result.url: result for result in results}

    assert set(by_url) == {"https://example.test/", "https://example.test/child"}
    assert by_url["https://example.test/"].attempts == 2
    assert calls["https://example.test/"] == 2
    assert by_url["https://example.test/child"].discovered_from == "https://example.test/"


def test_engine_does_not_retry_permanent_client_errors():
    calls = 0

    async def fetcher(url: str) -> FetchResponse:
        nonlocal calls
        calls += 1
        return FetchResponse(404, {"Content-Type": "text/html"}, "not found")

    engine = CrawlEngine(fetcher, backoff=BackoffPolicy(max_attempts=3, base_delay=0, jitter=0))
    results = asyncio.run(engine.crawl(["https://example.test/missing"]))

    assert calls == 1
    assert results[0].status == 404
    assert results[0].attempts == 1
