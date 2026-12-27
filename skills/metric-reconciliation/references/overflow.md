# Overflow

## Code Examples

### Bridge file

```json
{
  "metric": "revenue",
  "period": "2026-11",
  "opening": {"system": "stripe", "value": 48210.00},
  "closing": {"system": "quickbooks", "value": 46905.00},
  "items": [
    {"item": "refunds included in stripe only", "amount": -1105.00, "evidence": "status filter includes refunded"},
    {"item": "one-day boundary UTC vs local", "amount": 420.00, "evidence": "order 1182 lands Dec 31 UTC"},
    {"item": "gross vs net of payment fees", "amount": -380.00, "evidence": "quickbooks stores net"},
    {"item": "duplicate order 1182", "amount": -240.00, "evidence": "same customer email twice"}
  ],
  "tolerance": 0.01
}
```

### Run the check

```bash
python3 scripts/bridge_check.py bridge.json
# OPENING       48210.00  stripe
# 1  refunds included in stripe only      -1105.00  status filter includes refunded
# 2  one-day boundary UTC vs local          420.00  order 1182 lands Dec 31 UTC
# 3  gross vs net of payment fees           -380.00  quickbooks stores net
# 4  duplicate order 1182                   -240.00  same customer email twice
# CLOSING       46905.00  quickbooks
# residual 0.00 (tolerance 0.01): BALANCED
```

Exit code 0 means the bridge balances. Exit code 1 means either an open residual, reported as `UNEXPLAINED` on stdout, or invalid bridge input, identified by `invalid bridge:` on stderr. Fix invalid input before interpreting a residual; report an open residual rather than hiding it. Command-line usage errors exit 2.

Numeric inputs support at most 1,024 coefficient digits and a base-10 exponent between -1,024 and 1,024. Arithmetic is capped at 4,096 digits. Values beyond those limits are invalid input, preventing a short exponent from requesting unbounded work while preserving exact arithmetic for accepted values.

### Minimal query for one side

```sql
-- revenue, net of refunds, November, UTC
SELECT COUNT(*) AS rows, SUM(amount) AS total
FROM orders
WHERE status <> 'test'
  AND created_at >= TIMESTAMP '2026-11-01 00:00:00+00'
  AND created_at <  TIMESTAMP '2026-12-01 00:00:00+00';
```

Run the same query shape on both sides with only the table and the six spec fields changed. A different filter is exactly what the bridge has to measure.

## Anti-Patterns

- Adjusting the smaller number to match the larger one without a bridge.
- Treating the newer dashboard as the source of truth because it is newer.
- Reconciling percentages: a 3 percent gap can be 61 orders; compare counts, then rates.
- Closing the bridge by calling the leftover "other" or "rounding".
- Comparing the latest, still-loading day as if it were complete.
- Comparing a filtered total against an unfiltered total without saying so.
- Asking which number is right before writing the six-field spec.
- Copying the definition from the dashboard tooltip and skipping the owning system.

## Best Practices

- Write the spec first; most disagreements end at the period or the time zone.
- Keep every reconciling item on its own line with evidence, even small ones.
- Compute the gap by subtraction before building the bridge: B - A is the total the items must explain.
- Use the system that created the record for the canonical definition, and store it beside the metric.
- Turn every solved bridge into a drift guard with a tolerance.
- Prefer the source export over a screenshot; row counts prove a filter.

## Related Skills

- `dashboard-builder` for turning reconciled metrics into operational dashboards
- `finance-billing-ops` and `customer-billing-ops` for billing record ownership
- `cost-tracking` for spend and token accounting
- `production-audit` and `verification-loop` for checkable evidence
