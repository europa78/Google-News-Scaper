#!/usr/bin/env python3
"""Assemble the final daily digest from deduped + summarized stories.

Pure code. Validates the contract the summarizer subagents must meet,
then writes digest.json + digest.md. Exits non-zero (with a specific
reason) if any verification criterion fails, so the orchestrator can
detect failure and retry instead of shipping a broken digest.

Expected input (output/summarized.json):
{
  "clusters": [
    {"cluster_id": "c1", "headline": "...", "category": "...",
     "summary": "...", "sources": [{"title": "...", "link": "...", "source": "..."}]}
  ]
}
"""
import argparse
import json
import sys
from datetime import datetime, timezone

ALLOWED_CATEGORIES = {
    "Politics", "World", "Business", "Technology", "Science",
    "Health", "Sports", "Entertainment", "Other",
}


def fail(reason: str) -> int:
    print(f"VERIFY_FAIL: {reason}", file=sys.stderr)
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="output/summarized.json")
    ap.add_argument("--raw", default="output/raw_stories.json")
    ap.add_argument("--max", type=int, default=30)
    ap.add_argument("--out-json", default="output/digest.json")
    ap.add_argument("--out-md", default="output/digest.md")
    args = ap.parse_args()

    try:
        data = json.load(open(args.inp, encoding="utf-8"))
        raw = json.load(open(args.raw, encoding="utf-8"))
    except Exception as e:
        return fail(f"could not load inputs: {e}")

    clusters = data.get("clusters")
    if not clusters:
        return fail("no clusters in summarizer output")

    # --- Verification criteria (Goal-Driven Execution) ---
    seen_ids = set()
    raw_count = raw.get("count", 0)
    covered_sources = 0
    for c in clusters:
        cid = c.get("cluster_id")
        if not cid:
            return fail("cluster missing cluster_id")
        if cid in seen_ids:
            return fail(f"duplicate cluster_id: {cid}")
        seen_ids.add(cid)
        if not c.get("summary"):
            return fail(f"cluster {cid} missing summary")
        cat = c.get("category")
        if cat not in ALLOWED_CATEGORIES:
            return fail(f"cluster {cid} has invalid category: {cat!r}")
        srcs = c.get("sources") or []
        if not srcs:
            return fail(f"cluster {cid} has no sources")
        covered_sources += len(srcs)

    if len(clusters) > args.max:
        return fail(f"{len(clusters)} clusters exceeds max {args.max}")
    # Every raw story should be accounted for in exactly one cluster.
    if raw_count and covered_sources != raw_count:
        return fail(f"source coverage {covered_sources} != raw count {raw_count}")

    # --- Write outputs ---
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    digest = {
        "date": today,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "raw_story_count": raw_count,
        "cluster_count": len(clusters),
        "clusters": clusters,
    }
    json.dump(digest, open(args.out_json, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    lines = [f"# Daily News Digest — {today}", ""]
    lines.append(f"*{len(clusters)} stories from {raw_count} sources*", )
    lines.append("")
    by_cat: dict[str, list] = {}
    for c in clusters:
        by_cat.setdefault(c["category"], []).append(c)
    for cat in sorted(by_cat):
        lines.append(f"## {cat}")
        lines.append("")
        for c in by_cat[cat]:
            lines.append(f"### {c['headline']}")
            lines.append("")
            lines.append(c["summary"])
            lines.append("")
            src_links = ", ".join(f"[{s['source']}]({s['link']})" for s in c["sources"])
            lines.append(f"*Sources: {src_links}*")
            lines.append("")
    open(args.out_md, "w", encoding="utf-8").write("\n".join(lines))

    print(f"OK: {len(clusters)} clusters -> {args.out_json}, {args.out_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
