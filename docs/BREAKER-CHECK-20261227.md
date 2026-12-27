# BREAKER-CHECK 20261227

Scope: breaker residual faces not covered by circuit-check
(core/config/state machine) or circuit-check-b (dual-engine
adapter): BreakerCore read faces under tampered shapes and the
standalone libs/jarvis-core breaker. State judgement stays in
pybreaker; shape judgement stays in the sole authority
`src/common/circuit_value.py`.

Defects fixed (probe-proven):
1. `BreakerUnavailable` sanitized `self.name` but interpolated
   the raw name into the message: container/huge/newline names
   rode repr into errors. Message now uses the judged name.
2. Unknown/tampered state read as its repr/label and
   `can_execute()` returned True (fake allow). New
   `circuit_value.judged_state`: known states only, garbage
   fails closed as `open`; listeners/health/shell inherit it.
3. Tampered `_opened_at`/`reset_timeout` crashed `state`;
   tampered counters coerced (`True`->1, `"7"`->7) or crashed
   (None/NaN). Timing judged via moment/reset_timeout (garbage
   stays open, no half-open transition), counters via count
   (garbage reads 0).
4. libs/jarvis-core breaker constructed pybreaker with
   nonexistent kwargs (failure_threshold/recovery_timeout/
   timeout): import raised TypeError. Now real fail_max/
   reset_timeout/name surface. Unknown/unhashable names
   silently returned the api breaker; now ValueError, no echo.

Residuals: libs/jarvis-core remains a standalone duplicate
surface (src zero-import; deletion needs Hughes list approval,
not done here); stored bad rows read-judged, not rewritten or
deleted. Unverified: CI terminal, full conftest, resident old
tree, real pybreaker in this venv (missing; libs guard uses a
signature-faithful fake), Windows real machine.
