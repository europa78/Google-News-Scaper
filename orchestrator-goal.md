# Daily News Digest — Antigravity Orchestrator Goal

Paste this as your goal to the main Antigravity agent (or attach the
/schedule command to it for daily automation). It drives the full pipeline.
The two Python scripts do the deterministic work; you (the main agent)
handle the clustering and summarization, spawning parallel subagents for
the summarize step.

---

## Goal

Produce today's deduplicated, categorized news digest by running the
pipeline below. The run is DONE only when the verification script
(Stage 4) exits successfully — not merely when commands finish. If a
stage fails, diagnose, fix, and retry that stage (up to 3 attempts)
before reporting failure to me.

## Stage 1 — Fetch (terminal, deterministic)

Run in the terminal:
    python3 scripts/fetch_news.py --limit 30

Verify it prints `OK:` and that `output/raw_stories.json` exists with a
`count` between 1 and 30. If it prints `FETCH_ERROR` (e.g. a 403 or
network failure), STOP and report the exact error to me. Do not invent
stories.

## Stage 2 — Cluster / deduplicate (you, the main agent)

Read `output/raw_stories.json`. Group the stories so each distinct
real-world event becomes exactly ONE cluster, even when multiple outlets
cover it with different wording. Two stories belong together if they
describe the SAME underlying event (same vote, same launch, same
incident). Distinct-but-related events stay separate. Every story must
land in exactly one cluster; none dropped, none duplicated. Assign each
cluster a short id (c1, c2, ...). Write the result to
`output/clusters.json` as:
    {"clusters": [{"cluster_id": "c1",
                   "items": [{"title","link","source","snippet"}]}]}
Before continuing, verify total items across clusters == raw `count`.

## Stage 3 — Summarize + categorize (SPAWN SUBAGENTS IN PARALLEL)

For each cluster, invoke a subagent (use invoke_subagent) with this role
and an isolated context. Dispatch them concurrently — they are
independent. Each subagent receives one cluster's {cluster_id, items} and
must return ONLY this JSON:

    {"cluster_id": "<echo>",
     "headline": "<your own concise headline, not a copied title>",
     "category": "<one of: Politics, World, Business, Technology, Science,
                   Health, Sports, Entertainment, Other>",
     "summary": "<neutral, factual 2-3 sentences; no speculation beyond
                  what the titles/snippets support; no editorializing>",
     "sources": [{"title","link","source"}]}

Subagent instructions to pass through: do not invent facts; if snippets
are thin, keep the summary short; preserve ALL source items so coverage
accounting stays intact.

Collect every subagent's JSON and write
`output/summarized.json` as {"clusters": [ ...each result... ]}.

## Stage 4 — Assemble + verify (terminal, deterministic gate)

Run in the terminal:
    python3 scripts/assemble_digest.py

This enforces the hard criteria and exits non-zero with a `VERIFY_FAIL:`
reason if any are violated: no duplicate cluster ids; every cluster has a
summary; every category is in the allowed set; <= 30 clusters; source
coverage == raw story count (nothing dropped). If it fails, read the
reason, fix the offending stage (usually re-cluster or re-summarize one
cluster), and rerun Stage 4.

## Done

When Stage 4 prints `OK:`, report: today's date, how many raw stories
collapsed into how many clusters, the category breakdown, and the path
`output/digest.md`. Do not paste the whole digest unless I ask.
