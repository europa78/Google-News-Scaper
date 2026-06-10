# news-orchestra → Antigravity migration

This is the daily news-digest pipeline, migrated from Claude Code to
Google Antigravity 2.0. The judgment work (cluster + summarize) is driven
by Antigravity's dynamic subagents; the deterministic work (fetch +
verify) stays as the two original Python scripts, unchanged.

## What changed vs. the Claude Code version

| Claude Code piece                 | Antigravity equivalent                          |
|-----------------------------------|-------------------------------------------------|
| `.claude/agents/*.md` (authored)  | **None to migrate.** Antigravity spawns subagents dynamically via `invoke_subagent`; you describe the decomposition in the goal instead of authoring agent files. |
| `.claude/commands/daily-news.md`  | `orchestrator-goal.md` — paste as the agent's goal |
| `run_daily.sh` + cron             | `/schedule` command attached to the goal        |
| `CLAUDE.md`                       | Antigravity project context (optional)          |
| `scripts/fetch_news.py`           | **unchanged**                                   |
| `scripts/assemble_digest.py`      | **unchanged**                                   |

### The one real tradeoff
Claude Code let you author subagents as explicit, version-controlled files
with pinned prompts and tool scopes. Antigravity decides the decomposition
at runtime — less to maintain, but less deterministic control over exactly
how the fan-out happens. Fine for a news digest; reconsider if you ever
need the decomposition pinned and reproducible.

## Setup

1. Install Antigravity 2.0 (desktop app or the `agy` CLI) and sign in.
   Note: meaningful use generally requires a Google AI Pro subscription;
   there is a limited free tier.
2. Open this folder in Antigravity (or `cd` here for the CLI).
3. **Verify the scripts run** in Antigravity's terminal — this also
   confirms the live RSS fetch, which could not be tested in the build
   sandbox:
       python3 scripts/fetch_news.py --limit 30
   You should see `OK: wrote N stories to output/raw_stories.json`.
   If you see `FETCH_ERROR`, it's a network/locale issue, not the script.

## Run it once (prove the flow)

Give the main agent the contents of `orchestrator-goal.md` as its goal.
It will run Stage 1, cluster (Stage 2), spawn parallel summarizer
subagents (Stage 3), and run the Stage 4 verification gate. Watch the
subagent panel to see the parallel summarizers.

## Automate it

Once a manual run succeeds, attach Antigravity's `/schedule` command to
the same goal (e.g. daily at 7am). No cron, no shell runner needed —
Antigravity re-runs the pipeline on schedule and writes a fresh
`output/digest.md` each day.

## Model choice

Antigravity defaults to Gemini 3.5 Flash, which is well-suited to the
short summarization subtasks here. It also supports Claude models if you
prefer to match the original. Either works; Flash is faster and cheaper
for this workload.

## Files

- `orchestrator-goal.md` — the pipeline goal you hand the agent
- `scripts/fetch_news.py` — RSS fetch (stdlib, unchanged)
- `scripts/assemble_digest.py` — verification + digest assembly (unchanged)
- `output/` — created at runtime: raw_stories.json, clusters.json,
  summarized.json, digest.{json,md}
