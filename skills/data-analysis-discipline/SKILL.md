---
name: data-analysis-discipline
description: "Analytical judgment SSOT — load before analyzing CSVs, exports, funnels, or diagnosing spikes/drops (\"分析数据/排查异常/复盘数据\"). Enforces North-Star anchoring, raw archival, full baselines, right-censoring/scale controls, unknown-aware rates, and primary-source checks. Not for charts (data-visualization-discipline), HTML reports (report-with-html), or growth audits (product-growth)."
version: 1.0.0
author: daymade
license: MIT
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "daymade/claude-code-skills"
  upstream_commit: 8ccd473b29e0b7ad5ffed04a1acac5088d617add
  upstream_path: data-analysis-discipline/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Only data Hughes provided or authorized; raw data archived unchanged, no invented numbers, unknown stays unknown.

# Data Analysis Discipline

This Skill is the canonical **analytical judgment layer** that runs *before* you
draw charts or write recommendations. Polished visuals cannot rescue a biased
sample, a right-censored comparison, an unverified title guess, or a proxy metric
masquerading as a business outcome.

## Boundaries and mixed-task routing

| Question or task | Owner and execution order |
|---|---|
| Business-outcome anchoring, raw-input hygiene, baseline scope, age/scale/denominator rigor, primary-source falsification, causal boundaries | **This Skill** (`data-analysis-discipline`) |
| Chart form, visual encoding, dual axes, color semantics, visual 9-gate check (on already-verified numbers) | `data-visualization-discipline` |
| Standalone HTML report layout, decision-card UI component, browser QA, blind reader review | `report-with-html` |
| Customer-feedback discovery, retention/activation loops, SaaS growth audits | `product-growth` |
| External public claims, vendor pricing, or official specs | `fact-checker` |

**Mixed-task order:**
- *Chart critique with already-verified numbers* → start in `data-visualization-discipline`; invoke this Skill only if underlying denominators, aggregation, or causal claims fail inspection.
- *Growth diagnosis starting from raw exports* → run this Skill's Stages 1–3 for data hygiene and statistical validity, paired with `product-growth` for value-journey and feedback framing (preserving multiple requested outcomes when tradeoffs matter).
- *Diagnosis delivered as a standalone HTML report* → run this Skill (analytical truth) → `data-visualization-discipline` (chart judgment) → `report-with-html` (page layout and visual QA).

Load [Analytical Traps and Counterexamples](references/analytical-traps-and-counterexamples.md)
once when entering Stage 3 (for worked formulas, synthetic counterexamples, and
decision-threshold templates).

---

## Stage 1 · Anchor the Business Outcome and Inspect Schema

**Fix the decision target before writing aggregations.** You may inspect file
headers, row counts, and schemas read-only first so you do not guess available
fields, but lock the analytical target before computing summary metrics.

1. **Name the primary business outcome(s)**: the concrete downstream result the
   decision-maker actually cares about (e.g., qualified demos, paid activations,
   net revenue, resolved incidents, retained accounts). When the user requests
   multiple outcomes (e.g., volume and margin), retain them explicitly and expose
   tradeoffs rather than forcing a single metric.
2. **Apply the Proxy-Metric Alarm**: for every upstream metric you plan to report
   (views, clicks, completion rate, raw inquiry count), ask *"If this doubled
   while the business outcome stayed flat, would we call it a win?"* If no,
   demote it to a diagnostic input — never the headline or success target.
3. **Write the falsifiable question**: state the concrete choice (or descriptive
   question) this analysis must answer and what evidence would overturn the
   default hypothesis.

> **Stage 1 Handoff Check (complete before computing metrics):**
> - Primary business outcome(s) and any tradeoff axis: ___
> - Demoted proxy metrics: ___
> - Decision or descriptive question to answer + falsifying evidence: ___

---

## Stage 2 · Preserve Raw Inputs and Bound Scope Honestly

**Never mistake a narrow, ephemeral slice for the full population — and never
block a valid read-only analysis when external sources are unavailable.**

1. **Archive raw inputs only when authorized and destination-safe**:
   - Inside a maintained project with an established raw-data convention and
     user authorization, archive fresh exports (with checksums, source metadata,
     and export-window notes) into the project's canonical raw directory *before*
     pointing derived scripts at them.
   - **Destination privacy check**: before copying any raw export into a tracked
     repository, verify repository visibility and PII/secret boundaries. Never
     copy unredacted sensitive files into a public or unauthorized repo.
   - **Preserve records within authorized private or partner scope.** Verify
     the private repository or partner workspace's actual audience and its
     existing authorization to access the source dataset. Preserve full,
     traceable operational rows for downstream analysis within that scope.
     Redact or block public or unauthorized exposure. Require a verified
     restriction before stripping, masking, or withholding records within
     the authorized scope.
   - For read-only or ad-hoc scratch requests (or when archival is unauthorized),
     analyze the supplied files read-only and explicitly record *"read-only
     scratch scope; not archived."*
2. **Check ingestion integrity and unknown windows**:
   - Record exact observation timestamp, timezone, and coverage cutoff for each
     source. If timestamp metadata is absent, state *"cutoff unknown."*
   - Treat an empty or header-only export (`0` rows) as
     **`confirmation_required`**, not proven zero activity, until the export
     filter and date range are verified.
   - Distinguish *"observed row date min/max"* from *"selected query window"*;
     keep unconfirmed export windows labeled `window-unknown`.
3. **Establish the three-layer baseline (or mark missing layers explicitly)**:
   - **Self-history baseline**: available history segmented by operating regime
     (active vs. dormant/pre-change) using `P50`, `P25–P75`, `P90`, and max.
   - **Peer / benchmark pool**: comparable external or historical cohorts,
     strictly stratified by platform, channel, or segment.
   - **Downstream business ledger**: live CRM, order, ticket, or fulfillment
     system rather than stale snapshots.
   - When a layer is **unavailable, unauthorized, or inapplicable** to the user's
     request, record its exact status (`unavailable` / `unauthorized` /
     `inapplicable`) and state what conclusions remain bounded by its absence
     rather than fabricating coverage or stalling.
4. **Check downstream consumer parity**: if a scheduled BI job or dashboard reads
   archived batches from a separate synced root, verify whether the new batch is
   actually visible to that consumer before claiming the dashboard is updated.
5. **Reconcile the source population before claiming complete coverage.** Start
   with an independent list of in-scope accounts or feeds. For each source,
   verify the selected window and compare observed IDs with the downstream
   records at the same grain. A zero pending count or a matching total can
   coexist with an omitted account or with different records on each side.
   Count unique items, platform posts, and downstream business events separately
   when they answer different questions. Leave uninspected sources and unstated
   outcomes unknown. Confirm downstream outcomes in their own records.

Continued in [references/overflow.md](references/overflow.md).
