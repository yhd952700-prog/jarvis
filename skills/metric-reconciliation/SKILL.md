---
name: metric-reconciliation
description: "Reconcile two reports that disagree on the same metric before anyone acts on either number. Use when two dashboards, exports, APIs, or agent summaries show different values for the same metric (revenue, signups, orders, spend, churn) or when asked why the numbers do not match. Produces a six-field comparison spec, a bridge that accounts for every unit of the gap, the owning system for the definition, and a recurring check that keeps the number consistent."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/metric-reconciliation/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Metric Reconciliation

Two systems report the same metric and the numbers differ. The cause is rarely a broken tool: it is a date boundary, a filter, gross versus net, a currency, or a duplicate. This skill turns "the numbers do not match" into a reconciled bridge, one owning definition, and a check that keeps it consistent.

## When to Activate

- "Stripe says $48,210 and QuickBooks says $46,905 - which one is right?"
- "The dashboard shows 214 signups and the CSV export shows 207"
- "Reconcile the ad account against the shop's orders"
- "Two systems report different totals for the same month"
- "Our weekly report disagrees with the source export"
- "Why do these two charts not agree?"

## Core Concepts

### The system that creates the record owns the definition

A dashboard, export, or summary copies a number; it cannot redefine it. When two numbers disagree, the question is not which one is larger but which system created the record, and what the other side changed on the way.

### One gap, many reconciling items

The gap between two totals is the sum of small, named differences: a refund rule, a day boundary, a fee treatment, a duplicate, a currency date. If the items do not sum to the gap, the reconciliation is not finished.

## Workflow

### 1. Write the six-field comparison spec before pulling anything

Fix the same six fields on both sides:

| Field | What to write |
|---|---|
| Metric | the exact label the tool uses, not a paraphrase |
| Entity level | account, order, line item, user, or campaign |
| Period | start and end date, inclusive or exclusive, and the time zone |
| Population | the filters and segments applied (all, active, paid, excluding test) |
| Unit | currency and tax basis (gross or net), or the count unit |
| Snapshot | when the number was read; the latest day may still be loading |

If the two sides cannot be written in the same six fields, stop: that mismatch is the finding.

### 2. Name the owning system

Say which system created the record first and which one derives from it. Write it into the metric definition: owner, system of record, and the six fields above.

### 3. Pull both numbers with their own definition

For each side record: the value, the filter or segment shown, the date range as the UI displays it, and the read time. Copy the exact label; do not translate it.

### 4. Build the bridge

Build a waterfall from number A to number B, one reconciling item per line, each with a signed amount and the evidence that produces it:

| Step | Item | Amount | Evidence |
|---|---|---|---|
| A | System A total | 48210.00 | export rows 1284 |
| 1 | Refunds included in A only | -1105.00 | A status filter includes refunded |
| 2 | One-day boundary (UTC vs local) | 420.00 | order 1182 lands Dec 31 UTC |
| 3 | Gross vs net of payment fees | -380.00 | B stores net, A stores gross |
| 4 | Duplicate order 1182 | -240.00 | same customer email twice |
| B | System B total | 46905.00 | export rows 1261 |

Rules that keep the bridge honest:

- Every line is computed on the running total, so order changes the signs: gross-to-net before fees, then date cuts, then duplicates.
- Each line carries the query, filter, or record that proves the amount.
- Sum the items and compare with B - A. Run `python3 scripts/bridge_check.py bridge.json`; it exits 0 only when the residual is within tolerance.
- A residual that does not close is a line named "unexplained". Leave it open and say what evidence would settle it.
- Never force closure by putting the remainder in "other" or "rounding".

### 5. Decide and record the canonical definition

Pick the number and definition to use going forward and say why. Write it where the next person will find it, for example `metrics/<metric>.md`:

```markdown
# Monthly recurring revenue

- Owner: Finance (system of record: billing system)
- Metric label: "MRR (net of refunds)"
- Entity level: subscription
- Period: calendar month, UTC, both endpoints inclusive
- Population: active subscriptions, excluding internal test accounts
- Unit: USD, net of tax and payment fees
- Last verified: 2026-12-15 against 1,284 rows
```

List which dashboards or reports inherit a different definition and need the change.

### 6. Add a guard so it does not drift again

Keep the bridge file beside the definition. Before each scheduled run, fetch both current reports through approved read access, record the period and extraction time, and rebuild the opening total, closing total, and evidence-backed adjustments from those inputs. Then run the checker on the refreshed bridge. A drift guard fails when the new residual exceeds tolerance, which can reveal a changed filter, boundary, or rate.

Rechecking an unchanged bridge verifies only saved arithmetic. It cannot detect later changes in either report and must not be described as a current drift check.


Continued in references/overflow.md.
