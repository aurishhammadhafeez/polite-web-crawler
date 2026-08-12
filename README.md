# Polite Web Crawler

An async crawl scheduler with a replaceable HTTP adapter. The engine owns scheduling and crawl policy while the client owns transport, so the same scheduler can run against a fake fetcher, standard-library HTTP, or a platform-backed client.

## Controls

- bounded worker pool;
- independent semaphore and pacing clock per host;
- retries only for transient statuses and network exceptions;
- `Retry-After` support with exponential backoff fallback;
- canonical URL fingerprints with fragments removed;
- same-domain filtering, maximum depth, and maximum pages;
- result records that retain attempts, latency, parent URL, and error details.

## Run

```bash
make install
make verify
make crawl URL=https://example.com
```

The default client uses `urllib` and is intentionally lightweight. The fetcher boundary can be replaced with another HTTP or browser-backed transport without changing scheduling behavior.
