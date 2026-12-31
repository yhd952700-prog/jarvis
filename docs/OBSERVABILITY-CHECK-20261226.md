# OBSERVABILITY-CHECK 20261226

Scope: residual observability surfaces not covered by metrics-check
(prometheus labels), tracing-check (OTel spans/logs) or api-check
(api-usage ledger): `src/observability/models.py` +
`src/observability/store.py` + `src/observability/http_latency.py`.
Probe first, defects reproduced before fixing. New sole shape
authority `src/common/observability_value.py` (labels/attributes
delegate `metrics_value`/`tracing_value`).

## True defects fixed

1. **Metric round-trip missing, store wipes itself**:
   `ObservabilityStore._load`/`_merge_disk_state` called
   `Metric.from_dict`, which did not exist — any store file holding
   a metric failed to load and lost every span too. Implemented
   judged `Metric.from_dict`; tampered/non-dict rows now skip
   per-row instead of wiping the store, non-dict sections ignored,
   rows keyed by their judged id/name.
2. **Model garbage rode**: container span/trace ids (with token
   fields), container name, `kind="banana"`, `status="false"`,
   string attributes/timestamps/dropped-count all rode into
   `to_dict`/the store file; `from_dict` on a non-dict crashed;
   `set_attribute` unhashable key crashed and `api_key` rode
   plaintext; NaN metric observations and container attribute
   values rode; `ScopeSpans`/`Resource` garbage crashed or rode.
   All judged fail-closed (fresh uuid for garbage id, whitelists,
   redacted sensitive attributes, finite points only, bounded).
3. **Store garbage calls**: container `storage_path` crashed with
   repr, `emit_span("nope")` AttributeError, unhashable
   `get_span`/`filter_by_attribute` crashed, garbage `list_spans`
   filters crashed, garbage time-range crashed, and an attribute
   filter for a **missing key matched every span**. Clean
   TypeError/ValueError/None/[] now; missing key is no match;
   emit re-judges post-construction mutations; save is
   `allow_nan=False`.
4. **HTTP latency window poisoned/crashed**: container endpoint
   crashed `record_http_latency` (documented never-raises),
   NaN/inf/negative durations entered the window and crashed
   `http_latency_snapshot` (PercentileError), `"500"`/500.9
   fabricated 5xx, CRLF route template rode as a label, garbage
   metrics hooks were stored for the middleware to call. Judged
   endpoint/status/duration/hooks; garbage duration is no
   observation, snapshot samples finite-only.

## Verification

Guard `tests/test_observability_check_20261226.py` red 8 -> green 8.
Regression: see journal (`--noconftest` under load; CI terminal is
the final word).

Residual: stored bad rows are skipped on read, not rewritten
(deletion needs Hughes approval); CI terminal / full conftest /
resident old tree unverified.
