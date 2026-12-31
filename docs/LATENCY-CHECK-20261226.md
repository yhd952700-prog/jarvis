# LATENCY-CHECK 20261226

Scope: residual latency surfaces not covered by observability-check
(http_latency window), loadbalance/failover (endpoint average) or
provider/metrics checks: `src/mlops/monitoring.py` ModelMonitor
prediction latency, metric recording and SLA evaluation. Probe
first, defects reproduced before fixing. New sole shape authority
`src/common/latency_value.py` (millisecond judgement delegates
`failover_value.latency_ms`).

## True defects fixed

1. **Latency poisoned/diluted the average**: NaN/inf/negative
   latency entered `_latency_sum` (avg NaN/inf/negative),
   string/container latency crashed after the prediction count
   had incremented, bool read 1ms, and the default 0.0 counted
   as an observation diluting every average. Garbage is now no
   observation, the average divides by observed latencies only
   (default `latency_ms=None`), tampered sum/count reads finite.
2. **Latency SLA direction inverted**: 50ms against target
   100/threshold 200 judged `breached` with compliance 0 (the
   code comment admitted latency was not inverted). Latency-like
   metrics (latency/duration/elapsed/response_time/ttfb/
   round_trip) are now lower-is-better for status and
   compliance; accuracy-like metrics unchanged.
3. **Record shapes crashed/rode**: container model_id rode into
   stats, `is_error="false"` counted an error, string/negative
   window crashed init/record, list features AttributeError,
   NaN features/inf output/NaN ground-truth stored. All judged
   fail-closed, no partial count on garbage features.
4. **Metric/SLA garbage**: container metric name and NaN value
   stored/crashed, container timestamp rode, container sla_id
   unhashable crash, NaN SLA target/current rode, garbage
   `add_sla`/`evaluate_sla` crashed. Judged identities/values,
   clean TypeError/ValueError/None, tampered history rows
   skipped, result finite with status whitelist.

## Verification

Guard `tests/test_latency_check_20261226.py` red 5 -> green 6.
Regression: see journal (`--noconftest` under load; CI terminal
is the final word).

Residual: stored bad rows are skipped on read, not rewritten
(deletion needs Hughes approval); CI terminal / full conftest /
resident old tree unverified.
