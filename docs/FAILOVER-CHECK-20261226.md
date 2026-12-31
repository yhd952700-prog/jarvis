# FAILOVER-CHECK 20261226

Scope: fallback decision surface — upstream reason/hints, served
attribution, config fingerprints, cancel tokens, health
bookkeeping, and model-gateway load-balancer endpoint/config/
lifecycle/failover shapes. Provider identity/config/health shapes
stay in `provider_value` (delegated); circuit state judgement
stays in `circuit_breaking`/pybreaker; provider-check covered
chain construction/labels/health-registry shapes, not re-done.

New sole shape authority: `src/common/failover_value.py`.

Defects fixed (probe-proven):
1. Hints `"false"` read truthy: `_failover_decision` returned
   (fallback, rotate, record) all True and `_is_retryable_failure`
   True on all-`"false"` hints; list hints crashed both with
   AttributeError. Now hints judged true-True only via
   `failover_value.hints` (delegates `provider_value`), garbage
   reads no fallback. `should_compress` and `_hints_log` same
   authority.
2. `ProviderHTTPError` construction: list hints crashed, `"false"`
   hints read True, list reason/status string/NaN retry_after rode
   raw. Now status/retry_after/reason/hints/detail/kind/code/type
   judged at construction.
3. Served attribution repr: list model/owner/dict config id rode
   into `last_served_*` and the failover notice (billing ledger
   attribution). Now judged, garbage reads fallback/empty.
   Config fingerprint str()-ified garbage (list `['k']` collided
   with string `"['k']"`); now only real strings count.
4. Health bookkeeping duplicated served answers:
   `record_success` raising after a successful generation was
   caught as provider failure and re-ran the whole chain
   (duplicate generation/billing); `in_cooldown="false"` read as
   cooling. Now bookkeeping is best-effort, cooldown only true
   True, health errors never block the chain. Injected health
   registries are duck-judged (three callable methods), fixing
   two parent-tree reds where a stub registry was silently
   replaced by the process registry.
5. Stream cancel token garbage: `cancelled="false"` raised
   TurnCancelled masking the real provider error; list mode rode.
   Now only true True cancels, mode judged.
6. Load balancer endpoint shapes unjudged: `enabled="false"` read
   available, string weight crashed weighted selection, negative
   weight/latency NaN rode, health string crashed `get_stats`,
   list model/endpoint ids crashed unhashable, duplicate id
   moving models left a stale old-model route selecting the moved
   endpoint, registry unbounded. Now endpoint/pool/config shapes
   judged in `__post_init__` and on read, stale routes dropped,
   registry capped 1000, non-endpoint registration refused.
7. Load balancer lifecycle: `end_request(success="false")` recorded
   success, inf/string latency poisoned/crashed the average,
   health `check_fn` returning `"false"` read HEALTHY, garbage
   circuit config crashed construction, garbage strategy silently
   fell back. Now success/latency/check result/config/strategy
   judged; end-without-begin circuit recording contract kept.

Residuals: stored bad rows read-judged, not rewritten (deletion
needs Hughes approval). Unverified: CI terminal, full conftest,
resident old tree, real provider network.
