from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import json
import sys
from urllib.parse import urlsplit

from .client import fetch_url
from .engine import CrawlEngine
from .models import CrawlPolicy


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a polite, depth-limited crawl")
    parser.add_argument("seeds", nargs="+", help="Seed URLs")
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--max-depth", type=int, default=1)
    parser.add_argument("--delay", type=float, default=0.25, help="Per-host delay in seconds")
    parser.add_argument("--output", help="Optional JSONL output path")
    return parser


async def run(args: argparse.Namespace) -> list[dict]:
    domains = frozenset((urlsplit(seed).hostname or "").lower() for seed in args.seeds)
    engine = CrawlEngine(
        fetcher=fetch_url,
        policy=CrawlPolicy(
            allowed_domains=domains,
            max_pages=args.max_pages,
            max_depth=args.max_depth,
            per_host_delay=args.delay,
        ),
    )
    return [asdict(result) for result in await engine.crawl(args.seeds)]


def main() -> None:
    args = build_parser().parse_args()
    records = asyncio.run(run(args))
    rendered = "\n".join(json.dumps(record, sort_keys=True) for record in records)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as output:
            output.write(rendered + ("\n" if rendered else ""))
    else:
        print(rendered)
    print(f"crawled={len(records)}", file=sys.stderr)


if __name__ == "__main__":
    main()
