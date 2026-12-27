# METRICS-CHECK 20261226

Scope: residual metrics surfaces not covered by provider-check c
(providers_metrics), quality-check (eval metrics), trail-check
(audit_metrics flag): `src/observability/metrics.py` track_*/fence/
MetricCollector shapes + `src/reliability/metrics.py` registry shapes.
Probe first, defects reproduced before fixing.

## Defects (probe-verified)

1. Fake green flags: `set_provider_availability(p, "false")` read
   provider_up=1 and `set_fence_installed("false")` read
   fence_installed=1; `track_coordination(failed="false")` counted a
   failure. Only a real True counts now.
2. Container labels rode into exposition: dict provider/employee
   became `"{'token': ...}"` / `"{'x': 1}"` label values (secret
   riding + unbounded cardinality). Labels judged single-line
   bounded text, garbage folds into one `unknown` bucket.
3. Garbage numbers crashed mid-emission or poisoned histograms:
   negative/string/bool tokens raised after the request counter had
   already incremented; NaN duration entered the histogram; string
   duration raised. Durations/counts judged finite non-negative,
   garbage observations skipped, counters still count the event.
4. MetricCollector: `"500"`/500.9/True fabricated statuses, NaN/
   negative/string durations entered (or half-entered) the latency
   window and NaN crashed `collect_snapshot` p99. Only real-int
   100..599 statuses count; only finite non-negative durations
   sample; `is_probe` only real True.
5. Audit health: non-dict health crashed the snapshot, garbage age
   raised, inf age rode through, `failing="false"` read failing.
   Judged mapping, finite capped age, only real True failing;
   snapshot values always finite (one bad source -> 0.0).
6. Reliability registry: `register(object())` AttributeError,
   `get(["x"])` unhashable crash, garbage registry AttributeError,
   surrogate description crashed exposition encode, dict buckets
   silently used keys. Clean TypeError/ValueError/None now.

New sole shape authority: `src/common/metrics_value.py`
(label/flag/duration/count/gauge/rate/status/audit_health).
Counting, aggregation, percentile and exposition stay with their
existing authorities; no second metrics store.

Residual: stored bad rows not rewritten (Hughes deletion approval);
CI terminal / full conftest / resident old tree unverified.
