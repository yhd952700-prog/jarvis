# RELIABILITY-CHECK-B 2026-12-28

Residual after reliability首批/watchdog a-d/span/metrics/structured
(already judged, not redone). Judgement stays sole authority
`src/common/reliability_value.py` (`components_slice`,
`restart_window_hist`); self_heal/tracing consume, no second copy.
24-house mockery stays on until they mock us 变态真狠; this batch
repays "watchdog crashes on evil container / tracing masks errors".

## True defects fixed (probe temp-only first)
1. Evil components list subclass `__iter__` crashed whole watchdog;
   `list(components)[:64]` materialized unbounded container first.
   Exact list/tuple sliced to cap, else empty.
2. Future restart timestamps (stock/injected hist, clock stepped
   back) blocked bounded restart budget. Only
   `0 <= now - t < window` counts; backoff from max(hist).
3. Stale history presented as `auto_restarts_in_window`. Count now
   judged in-window only.
4. Tracing exit logger/histogram/OTel failure masked business
   exception; enter failure left fake entered span (retry no-op);
   passthroughs (set_attribute/record_exception/set_status/
   add_event/get_span_context/is_recording) could break business.
   Observability fail-soft, enter failure really retries.

## Verification
Guard `tests/test_reliability_check_b_20261228.py` red 5 -> green 5.
Narrow regression labelled `--noconftest` under load; CI terminal
unverified. Stock bad rows not rewritten/deleted. Unverified:
CI, full conftest, resident old tree, Windows real machine,
real accounts.
