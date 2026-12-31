# LOADBALANCE-CHECK 20261226

Scope: model-gateway load balancer本体 (selection, begin/end
lifecycle, health checking, connection pool, circuit-breaker
admission, failover pick, stats). Endpoint/config/lifecycle
shapes stay in `failover_value` (extended this round, still sole
authority); circuit state judgement stays in
`circuit_breaking`/pybreaker; failover-check covered shapes,
not re-done.

Defects fixed (probe-proven):
1. `begin_request` had no availability gate: disabled, unhealthy
   and full endpoints all began (current_connections exceeded
   max). Now begin is atomic under the LB lock: endpoint must be
   available, circuit must peek-allow, pool must acquire, then
   half-open admission is consumed; any refusal leaves counters
   and pool untouched.
2. Selection consumed half-open slots: `_get_available_endpoints`
   called consuming `allow_request`, so two mere selects (no
   begin) exhausted half_open_limit=2 and the endpoint vanished.
   Now selection/failover peek non-consumingly
   (`peek_allow`); only begin consumes. Breaker admission is
   lock-guarded.
3. Health thresholds/enabled were dead config: one failure marked
   unhealthy despite failure_threshold=3, and checks ran with
   enabled=False. Now consecutive streaks via
   `failover_value.health_transition`: single failure degrades,
   threshold consecutive failures unhealthy, recovery from
   unhealthy needs success_threshold consecutive successes
   (one success from other states stays healthy, existing
   contract). Disabled config never calls check_fn and never
   rewrites health. Streaks reset on remove/re-register.
4. Pool shrink never took effect: re-registering an endpoint
   with smaller max_connections kept the old pool_size (begin
   x3 over max=1). Re-registration now resizes the pool; pool
   acquire/release are lock-guarded and active in-flight count
   is never clamped away by a shrink.
5. Empty-model endpoints registered unreachable yet counted;
   now registration refuses empty/garbage model_id. Endpoint
   metadata was shallow-copied (nested mutation aliased in);
   now deep-copied bounded. Empty model routes and round-robin
   counters are pruned on remove/move (add/remove cycles no
   longer leak per-model state).
6. Failover preferred unknown latency: avg_latency_ms=0 (never
   measured) beat a measured 50ms. Failover and least-latency
   now share `failover_value.latency_rank` (unknown ranks last).
   Weighted pick could land on a zero-weight endpoint at
   pick=0; zero weight now never picks while positives exist.
   Stats healthy count now derives from the same normalized
   per-endpoint health it reports. IP-hash request key judged
   at 1024 chars, not the 256 endpoint-id cap.

Residuals: health timeout_seconds is not enforced on a sync
check_fn (no thread faking); stored bad rows read-judged, not
rewritten (deletion needs Hughes approval); endpoint objects
are live references by existing contract. Unverified: CI
terminal, full conftest, resident old tree, real endpoints.
