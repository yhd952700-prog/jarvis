---
name: cost-tracking
description: "Report recorded LLM token usage, spending, and budgets from a local usage log the user points to, with breakdowns by model, session, or date. Use when the user asks what recorded usage cost; for designing cheaper pipelines use cost-aware-llm-pipeline instead."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/cost-tracking/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cost Tracking

Report recorded token usage and spend from a local usage log. This skill is
read-only reporting: it never installs a tracker, hook, or plugin, never
changes budgets or spend limits, and never sends usage data anywhere.

## Where the data lives

Use only a log the user names, or the usage surface the host already exposes
(for Jarvis, its own usage/settings view is authoritative for Jarvis spend).
Do not assume a fixed home-directory path and do not go looking through
other tools' private state directories.

A common log shape is JSONL with one cumulative snapshot per session-stop.
Each row is a **cumulative snapshot for that session**, so to total spend you
take the **latest row per `session_id`** and sum across sessions — summing
every row multiply-counts. If the log instead records one row per API call,
sum the rows; establish which shape you have from the fields and a few
sample rows before totalling, and say which you assumed.

Row schema (cumulative-snapshot shape):

| Field | Meaning |
| --- | --- |
| `timestamp` | ISO timestamp of the snapshot |
| `session_id` | Session identifier |
| `transcript_path` | Path to the session transcript |
| `model` | Model used |
| `input_tokens` / `output_tokens` | Token counts |
| `cache_write_tokens` / `cache_read_tokens` | Prompt-cache token counts |
| `estimated_cost_usd` | Precomputed cumulative cost in USD for the session |

Prefer `estimated_cost_usd` over hand-calculating pricing — model and cache
prices change, and the tracker that wrote the log is the source of truth for
its own estimates. Label figures as estimates when the field is estimated.

## When to Use

- The user asks "how much have I spent?", "what did this session cost?", or
  "what is my token usage?"
- The user mentions budgets, spending limits, overruns, or cost controls and
  wants the recorded numbers.
- The user wants a cost breakdown by model, session, or date, or a CSV export
  of their own log.

## How It Works

First verify the log exists and is readable. If it is missing or empty, do
not fabricate usage data: say no recorded usage was found at that path and
ask where the records live.

Then aggregate with a small read-only script in whatever runtime the project
already uses. The reduction that matters:

```text
rows      = parse each JSONL line, skipping malformed lines (count them)
latest    = for each session_id, keep only the row with the newest timestamp
total     = sum of estimated_cost_usd over latest
by_model  = group latest by model, sum, sort descending
by_day    = group latest by the date part of timestamp
```

For a session drilldown or CSV export, iterate the same `latest` set (or the
raw rows for a raw CSV, labelled as raw) and print only the fields needed.
An export stays local unless the user explicitly asks to send it somewhere.

## Reporting Guidance

When presenting cost data, include today's spend vs yesterday, total across
all sessions, a by-model breakdown, and session count. Format sub-dollar
amounts with four decimals, larger amounts with two. State the log path, the
date range covered, how many malformed rows were skipped, and whether rows
were cumulative snapshots or per-call records.

## Anti-Patterns

- Do not sum every row of a cumulative-snapshot log — reduce to the latest
  row per `session_id` first.
- Do not estimate costs from raw token counts when `estimated_cost_usd` is
  present.
- Do not assume a log exists, or invent one, without checking.
- Do not hard-code current model pricing in user-facing answers.
- Do not recommend installing unreviewed hooks or plugins that execute
  arbitrary code to obtain usage data.
- Do not read other tools' private state, transcripts, or credentials while
  looking for usage numbers; report only from the named log.

## Related

- `cost-aware-llm-pipeline` — model-routing and budget-design patterns for
  spending less in the first place.
- `context-budget` — context and token-budget planning.
- `strategic-compact` — context compaction to reduce repeated token spend.
- `prompt-caching-strategy` — cache hit-rate work when cache tokens dominate.
