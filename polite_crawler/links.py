from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin

from .models import canonical_url


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href:
            self.hrefs.append(href)


def extract_links(body: str, base_url: str) -> list[str]:
    parser = _AnchorParser()
    parser.feed(body)
    return list(dict.fromkeys(canonical_url(urljoin(base_url, href)) for href in parser.hrefs))
