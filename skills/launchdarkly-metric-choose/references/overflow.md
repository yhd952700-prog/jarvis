**When recommending metrics for a release plan:**
- **2–3 metrics maximum.** More than that turns the plan into a burden on every release, including ones where the metrics don't apply well.
- **Only recommend metrics with a long, stable event history.** If an event has been flowing reliably for months, it's a safe default for every release in the environment. Occasional gaps will create problems at scale.
- **Push back on additions.** If the user proposes more than 3, ask which ones they'd remove. The discipline of choosing is the point.
- **Explain scope.** A release plan belongs to one environment, so a production plan applies only to production releases. Help the user think through whether they want the same metrics in staging (where baselines may differ), which needs its own plan there.

Typical strong release plan candidates: error rate, a core conversion or engagement metric, latency.

### Step 5: Deliver the Recommendation

Output a clear, named list. Be explicit about what each metric is for and what's already covered:

```
Recommended metrics for: new checkout flow guarded rollout (environment: production)

ALREADY IN THE DEFAULT RELEASE PLAN ("Guarded rollout", production):
  ✓ api-error-rate    (count, LowerThanBaseline)
  ✓ p95-latency       (value, LowerThanBaseline)

ADDITIONAL — recommended for this rollout:
  ✓ checkout-conversion  (occurrence, HigherThanBaseline)
    → Confirms the rollout isn't degrading the core conversion the feature targets

⚠ page-load-time — no recent events. Instrument the event before including it,
  or remove it from the list to avoid a false rollback trigger.
```

Then close with next steps:
- If a metric the user needs doesn't exist → use the **metric-create** skill
- If an event isn't flowing → use the **metric-instrument** skill
- Once the list is confirmed → configure the guarded rollout or experiment (via the LaunchDarkly UI or API)

## Important Context

- **Mid-experiment metric changes require a restart.** LaunchDarkly snapshots the metric configuration when an experiment starts. Adding, removing, or changing metrics after launch requires stopping the experiment and restarting it — historical data from before the change is not comparable. Raise this immediately if the user mentions they're mid-experiment.
- **A primary metric with no events is worse than no primary metric.** The experiment produces no statistical output. Event health is a hard requirement for the primary metric.
- **CUPED and percentile analysis are incompatible.** If the experiment uses CUPED variance reduction, percentile-based metrics (e.g. p95 latency) silently degrade to mean-based analysis. Flag this if the user selects a percentile metric in a CUPED-enabled experiment.
- **Context kind mismatches cause missing data.** If the metric event is tracked with a `device` context but the experiment randomizes on `user`, the event won't be attributed correctly. Confirm that the context kind in `track()` calls matches the experiment's randomization unit.
- **Release plan metrics must match the plan's randomization unit.** Every metric in a guarded release plan must have an `analysisUnits` entry for the plan's `randomizationUnit`. If the user proposes metrics with mismatched context kinds, flag it before they try to configure the plan.

## Related Skills

- [`launchdarkly-metric-create`](../launchdarkly-metric-create/SKILL.md) — create a metric that doesn't exist yet
- [`launchdarkly-metric-instrument`](../launchdarkly-metric-instrument/SKILL.md) — add a `track()` call so events start flowing
- [`launchdarkly-release-plans`](../../release-autopilot/launchdarkly-release-plans/SKILL.md) — create or change an environment release plan and its metrics
