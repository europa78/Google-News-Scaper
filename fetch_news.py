#!/usr/bin/env python3
"""Fetch top Google News stories from the public RSS feed.

No LLM, no HTML scraping. Pure stdlib so the orchestrator has zero
install friction. Writes a structured JSON file the dedupe/summarize
stages consume.

Usage:
    python3 fetch_news.py [--limit 30] [--lang en] [--country US] [--out PATH]
"""
import argparse
import json
import sys
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape
import re

FEED = "https://news.google.com/rss"


def build_url(lang: str, country: str) -> str:
    q = urllib.parse.urlencode({"hl": lang, "gl": country, "ceid": f"{country}:{lang}"})
    return f"{FEED}?{q}"


def strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", unescape(text or "")).strip()


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (news-orchestra)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse(xml_bytes: bytes, limit: int) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = []
    for i, item in enumerate(root.iter("item")):
        if i >= limit:
            break
        title = item.findtext("title", default="").strip()
        link = item.findtext("link", default="").strip()
        pub = item.findtext("pubDate", default="").strip()
        desc = strip_tags(item.findtext("description", default=""))
        source_el = item.find("source")
        source = source_el.text.strip() if source_el is not None and source_el.text else ""
        items.append({
            "id": f"story-{i+1:02d}",
            "title": title,
            "link": link,
            "source": source,
            "published": pub,
            "snippet": desc[:500],
        })
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--country", default="US")
    ap.add_argument("--out", default="output/raw_stories.json")
    args = ap.parse_args()

    url = build_url(args.lang, args.country)
    try:
        xml_bytes = fetch(url)
    except Exception as e:
        print(f"FETCH_ERROR: {e}", file=sys.stderr)
        return 2

    items = parse(xml_bytes, args.limit)
    if not items:
        print("PARSE_ERROR: no items found in feed", file=sys.stderr)
        return 3

    payload = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source_url": url,
        "count": len(items),
        "stories": items,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"OK: wrote {len(items)} stories to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
