from __future__ import annotations

import asyncio
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .models import FetchResponse


def _fetch_blocking(url: str, timeout: float) -> FetchResponse:
    request = Request(url, headers={"User-Agent": "polite-web-crawler/0.1 (+repository)"})
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")
            return FetchResponse(response.status, dict(response.headers.items()), body)
    except HTTPError as exc:
        body = exc.read().decode(exc.headers.get_content_charset() or "utf-8", errors="replace")
        return FetchResponse(exc.code, dict(exc.headers.items()), body)


async def fetch_url(url: str, timeout: float = 20.0) -> FetchResponse:
    return await asyncio.to_thread(_fetch_blocking, url, timeout)
