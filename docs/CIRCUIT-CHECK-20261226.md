# CIRCUIT-CHECK 20261226

Scope: circuit-breaker本体 (BreakerCore/pybreaker shell,
resilience CircuitBreaker, router shell restore/setters, health
snapshot). Failover/loadbalance-check covered hints, endpoint
shapes and half-open admission; not re-done. State judgement
stays in pybreaker; shape judgement is the new sole authority
`src/common/circuit_value.py`.

Defects fixed (probe-proven):
1. Identity/config unbounded: list name became repr
   `"['x', 'y']"`, newline/300k-char names rode into errors and
   the health snapshot, fail_max/success_threshold/reset_timeout
   accepted 1e18-scale values (effectively never trip / never
   recover), non-callable on_state_change silently swallowed.
   Now name is single-line bounded text, thresholds 1..1000,
   reset_timeout (0, 86400]s, listener must be callable.
2. `expected_exceptions` accepted BaseException types:
   KeyboardInterrupt/SystemExit counted as downstream failures.
   Now only Exception subclasses, tuple shape bounded.
   Resilience shell also treated explicit `()` as default;
   only None defaults now.
3. Non-callable call target counted as a failure (core
   fail_counter and shell metrics), so a wiring bug could trip
   the breaker. Now TypeError before any accounting.
4. Resilience config was a live mutable object: mutating
   `cb.config.recovery_timeout = "x"` crashed `_open_error`
   formatting and desynced from the core. `config` now returns
   a copy derived from core values; open-error/repr/listener
   events read core identity. Config dataclass validates in
   `__post_init__`. State listeners: non-callable refused,
   registry capped at 1000, duplicates still deduped.
5. Metrics shape rode garbage: string/negative/bool counts and
   inf times entered `to_dict`/health. Construction and read
   both clean via circuit_value (garbage reads 0/None).
6. Router restore dropped partial failure_count (< threshold
   read back 0), ignored HALF_OPEN state and success_count,
   crashed on string counts, accepted list model_id / string
   state / garbage times. Now all shapes judged; partial
   failures replay, half-open restores via force_half_open
   plus success replay (reaching threshold closes naturally).
7. Shell setters silently ignored garbage: `state = "OPEN"`
   no-op, `failure_count = False` reset the breaker (False==0),
   garbage success_count accepted. Now garbage/bool raises
   ValueError; valid-int legacy no-op contract retained;
   HALF_OPEN assignment truly enters half-open. Snapshot
   open_names sanitized (mutated list name no longer reprs).

Residuals: stored bad rows read-judged, not rewritten (deletion
needs Hughes approval); context-manager use does not reserve a
half-open admission slot (call path remains pybreaker-judged);
closed-state success_count restore is validated but not
replayed (pybreaker closed success counter is 0 by semantics).
Unverified: CI terminal, full conftest, resident old tree,
real endpoints.
