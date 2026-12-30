`confidence` — `high` when tokens + model + outcome are clear; `medium` when allocation across obs is judgmental; `low` when evidence is thin.

Unpriced models (not in the price list, or a negative "variable" price) are listed by name with their tokens and add nothing; they are never priced at zero silently.

## Behavior metrics (heuristic until reviewed)

A second pass over the same transcripts tags every user turn human / bot / unknown (relayed agent prompts are not the report owner's own words), finds frustration episodes, and runs the pattern detectors from the Frustration Arc study: invented human gates, broke working things, wrong or expensive model, over-engineering, did something not asked, fake output, false "done", wrong tool or contact, bad outbound (incidents × recipients, never dollars), memory or rule loss, jargon, unclear cause, plus tool errors and hedging (a caveat given when the answer was already available). Four summary tiles; everything else in Details. Explicit `STEER from <name>:`, `RESET from <name>:` and `CORRECTION from <name>:` labels are treated as automated relays for any name. A configured owner name also treats a third-person relay (`<name> asked`, `said`, `wants`, `greened`, or `approved`) as automated; with no owner name that check stays name-free. Every count is labeled `heuristic` until reviewed or classified. The optional classifier (`--classify`) is off by default, capped at $2.00 per run, uses only a regular inference `OPENROUTER_API_KEY`, and its spend is shown separately.

## Money labeling

| Label | Meaning |
|-------|---------|
| **Measured** | Provider-reported spend from a sanctioned source (today: the OpenRouter per-key snapshot, shown with its UTC bucket label) |
| **Estimated** | Measured transcript tokens × OpenRouter list price per MTok (the formula above) |
| **Extrapolated** | Sessions with no transcript on this machine, from the observer-token ratio; always "low confidence" |
| **Unavailable** | No measured value — write `measured spend unavailable`, never `$0 spent` for unknown |
| **risk_exposure** | Severity / qualitative unless real cash is at stake (seats, refunds, SLA) |

`cost_basis` on each line item: `estimated_usage`, `measured_provider`, or `extrapolated`. Dollars are shown to two decimals everywhere (`$109.25`); every figure carries its label and basis.

## Line-item schema

Each row in `line-items.csv` / `report.json.line_items`:

| Field | Notes |
|-------|-------|
| `work_item_id` | Stable id (`WI-1` …) |
| `title` | Human work-item title (ALWAYS invent at review; drafts use the session's first prompt) |
| `scope` / `project` / `worktree` | Period, session or project; primary project; worktree when relevant |
| `session_ids` / `content_session_id` | Mem session id(s) and the transcript join key |
| `status` | `shipped` / `completed` / `in_progress` / `abandoned` / `blocked` |
| `category` / `work_category` | One of the six work categories |
| `failure_type` / `failure_signals` | Empty or failure types (Rework lives here) |
| `cost_measured` | Number or `unavailable` |
| `cost_estimated` / `cost_extrapolated` / `attributed_usd` | List-price estimate; extrapolation for sessions with no transcript; the one used |
| `wasted_cost` / `recovery_cost` / `productive_cost` | USD from the behavior union (0 if none) |
| `risk_exposure` | `none` / `low` / `medium` / `high` (non-dollar unless real cash) |
| `evidence_ids` / `summary_ids` | Observation and summary IDs |
| `agent_tokens` | `{input, output, cache_write_5m, cache_write_1h, cache_read}` |
| `observer_tokens` | Note-taker tokens, Details only |
| `model` / `model_prices_usd_per_mtok` | Dominant model and the prices used |
| `cost_basis` | `estimated_usage` / `measured_provider` / `extrapolated` |
| `label_source` | `keyword` (draft) / `llm` / `human`, with `reviewed_by` and `reviewed_at_pt` |
| `device` | `local`, `remote-N`, or an export label such as `mac` |
| `behavior_counts` | Pattern hits in this session |
| `recommended_action` / `confidence` / `date_pt` / `notes` | One lever; high/medium/low; PT day; one plain sentence |

## Deliverables

`acr.py` writes one directory containing:

1. **`report.html`** — self-contained (inline CSS, no script, no external resources), Timing-style
2. **`report.pdf`** — from `report.print.html` with headless Chrome (`google-chrome` on PATH, else Chrome's standard install location on macOS and Windows); when Chrome is missing the run says "PDF skipped, HTML is canonical"
3. **`report.json`** — window, scope, spend, totals, by_day, by_model, by_device, line_items, wins, behavior, timeline
4. **`line-items.csv`** — one row per work item
5. **`evidence.json`** — observation IDs cited, short titles, observer tokens, model, session ids
6. **`labels.review.json`** — the drafted labels for the review pass

### Manager-facing HTML sections (required order)

1. **Hero** — dollars with its tag (ESTIMATE / MEASURED), the basis sentence, "N things finished, about $X each", the extrapolated line, "Measured provider spend: unavailable" when it is, and the story sentence (computed, never hand-written)
2. **Wins vs mistakes** — the cost-of-mistakes line (low figure), wins shipped (merged PRs, published versions, praise; cost "unmeasured" until sessions are linked to PRs), and two timelines on one PT-day axis
3. **Cost ribbon** — every piece of work as a block sized by cost, waste hatched, in-progress striped
4. **Where the money went** (donut by kind of work) · **Day by day** (stacked bars, empty days say "no agent work") · **How much was useful** (the ring, the behavior strip with at most four tiles)
5. **What got done** — one folded row per work item, most expensive first, draft labels marked
6. **Worth your attention** — at most three, computed
7. **Details & evidence** (folded; open in the PDF) — wins, mistakes by day, behavior pattern table with the upper bound, rule effectiveness, spend and pricing, models, failure accounting, line items, devices, unmatched transcripts, unpriced models, label counts, the honesty rules, links to the CSV and JSON

## Truthfulness rules

Positive truth rules only:

1. Label estimate vs measured (`cost_basis` = `estimated_usage` or `measured_provider`).
2. Say **measured spend unavailable** when unmatched — never "$0 spent" for unknown.
3. Use **completed outcomes** as the unit (cost per completed outcome).
4. Keep `risk_exposure` non-dollar unless real cash/remediation is at stake.
5. Invent human work-item titles; observation titles are evidence-only.
6. Progressive Mem Search; evidence IDs live in the appendix.
7. Put Rework under `failure_type` only.
8. Default scope to most recent sessions unless the user names another.

Added by the rebuild, same spirit: the note-taker's cost is separate and never in the headline; keyword labels are drafts until reviewed; Grok Bot and Mac figures are "unavailable" or "extrapolated (low confidence)", never $0 and never guessed; the live database is only ever opened read-only (every run works on a snapshot).

## Recipe (orchestrator)

All commands from the skill directory; `OUT` is one run directory (for example `/tmp/acr-weekly/run`). Every step is idempotent.

1. **Prices** — `python3 scripts/acr.py prices --out $OUT` (OpenRouter list prices; `--prices <saved prices.json>` to run offline; no key needed).
2. **Collect** — `python3 scripts/acr.py collect --out $OUT` (default window) or `… --start YYYY-MM-DD --end YYYY-MM-DD`, `… --session <id>`, `… --project <name> --start … --end …`.
3. **Rollup**: `python3 scripts/acr.py rollup --out $OUT` with the same period flags. Writes report.json, line-items.csv, evidence.json, labels.review.json. Options: `--wins-repo OWNER/REPO` (opt into repository-wide merged PRs; repeatable, off by default), `--no-gh` (skip all GitHub lookups), `--classify` (see above), `--rules-dir <house rules>` (rule effectiveness), `--owner-name NAME` (name-keyed detectors, which match the full name and its first word; default `ACR_OWNER_NAME`, then `git config user.name`; name-free patterns when those are unset, and an empty `ACR_OWNER_NAME` forces the name-free patterns).
4. **Review**: for each line item in `labels.review.json`, `get_observations` on its `evidence_ids` (not whole timelines), confirm or change `category`, `failure_type`, `status`, and the title; write the reviewed file with `reviewed_by` (the actual model id or the human reviewer's name). A review counts as human when the entry sets `"label_source": "human"`, or when `reviewed_by` matches the report owner's name or first name (`--owner-name`, else `ACR_OWNER_NAME`, else `git config user.name`). With no owner name configured, set `"label_source": "human"`; no personal name is assumed. Apply with `python3 scripts/acr.py review --apply <reviewed.json> --out $OUT` (pass the same `--owner-name` when you use one). Items left unreviewed stay marked "draft label".
5. **Render** — `python3 scripts/acr.py render --in $OUT/report.json --out $OUT --print`.
6. **PDF** — `python3 scripts/acr.py pdf --out $OUT` (skipped with a message when Chrome is missing).
7. **Optional, needs the user's approval, measured OpenRouter spend**: with a regular inference key in the environment, `OPENROUTER_API_KEY=… python3 scripts/acr.py measure-openrouter --out $OUT` before step 3. Without the key the file says `unavailable` and nothing else changes.
8. **Optional, needs the user's approval, additional device export**: `python3 scripts/acr.py rollup … --device-usage <device-usage-mac.json>` (see Gaps and gates).
9. Return absolute paths, the skill slug `agent-cost-report`, the headline dollars with their label, the mistakes line, the wins, PDF yes/no, and how the report answers the five product questions.

## Gaps and gates

The optional credential and device steps need the report owner's explicit approval. Without those inputs, keep the report's unavailable or extrapolated labels.

- **OpenRouter key (needs the user's approval)**: a regular inference `OPENROUTER_API_KEY` supplied as an environment variable through the user's secure credential mechanism; never a management or provisioning key, never read from a settings file, never printed or written to any output. The per-key endpoint gives UTC day/week/month snapshots, so the figure is shown with its bucket label and switches the hero to MEASURED only when the bucket fully covers the report window. A range-by-day source (`/api/v1/activity`) exists but needs a management key, so it is not implemented (G5).
- **Additional devices (optional, needs the user's approval)**: if relevant sessions exist on another device, merge a usage export to replace extrapolated cost with token-based estimates. For example, the device owner can run `python3 scripts/acr.py collect --export-device mac --start YYYY-MM-DD --end YYYY-MM-DD --out ~/acr-export` from a checkout of this skill (Python 3.9+) and share `~/acr-export/device-usage-mac.json`. This export contains IDs, timestamps, token counts and model names, without prompt or observation text, settings or paths. An agent may run the export and transfer only that file through authorized device tooling after the user approves the specific window, device and destination. Approval for one run does not authorize another. Merge with `--device-usage`; joined sessions become `estimated_usage` with the export's device label. Skip this step when there is no additional device.
- **Grok Bot usage (optional service)**: this report does not retrieve Grok Bot account usage and shows "Grok Bot usage: unavailable". Do not infer dollars or seat counts. A future manual measurement would need the actual submitter's name and date, rather than a fixed identity.
- **Wins from GitHub (read-only)** — besides box transcripts and ship observations, `rollup` lists merged PRs with `gh pr list --state merged` for the repos in `--wins-repo` (disabled unless supplied; repeat the flag to select multiple repositories), filtered by merge time inside the PT window and deduplicated by repo and PR number. This explicit source lists repository-wide activity, not just PRs authored by you. When `gh` is missing, unauthenticated or rate-limited, that source reads "unavailable" in Details and the report still completes; it is never a zero. `--no-gh` turns every gh call off.
- **Win cost (unmeasured until R4)** — sessions are not linked to PRs today, so every win reads "unmeasured (session not linked to PR)". Once commits carry a `Claude-Session: <content_session_id>` trailer (G13: trailer only, bare id), PR and publish wins get `ESTIMATED · session-linked` costs. There is no fallback estimate (G11).
- **Merge to main, npm publish, `/version-bump`**: each needs the repository owner's separate approval. Follow the repository's contribution rules for branches and pull requests.

## Keeping copies in sync

The plugin directory is the source of truth. `python3 scripts/acr.py sync-check` compares `SKILL.md`, `CHECKSUMS.txt` and `scripts/**` against the house copy (`~/agent-data/workflows/agent-cost-report/`) and the four mirror plugins (`claude-mem-cursor`, `claude-mem-grok-bot`, `cowork`, `openclaw`, each under `skills/agent-cost-report/`) and exits 1 on drift; `--write` copies plugin → destinations and re-checks (G2). `CHECKSUMS.txt` is `sha256sum -c` compatible.

## Related

- claude-mem `mem-search` skill — progressive recall
- `plans/2026-09-25-agent-cost-report-weekly.md` — the rebuild plan, decisions G1–G16, and the verification targets

## Creed

**Claude-Mem skill · outcomes first · estimates labeled · most recent by default · rework under failure_type · progressive recall · HTML is canonical · humans see what the agent did and why it cost money.**
