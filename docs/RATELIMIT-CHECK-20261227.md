# RATELIMIT-CHECK 20261227

Residual rate-limit shapes only. Prior judged surfaces not redone:
ratelimit-sweep (gateway scope/TOTP/budget/integrations), rate-sweep
(rate_value/computer/integrations/gateway-config/voice), limit-check-b
(security shell), throttle-check (login throttle), middleware-check
(guard/rate middleware).

True defects (probe-proven) and fixes, judgement stays in the sole
counting authority `src/common/rate_counting.py`:
1. Container namespace `str()`/repr (secret included) rode into the
   limits storage key. Namespace now a bounded token, else
   RateCountingError.
2. 200k-char / newline keys accepted unbounded. Key now bounded
   single-line (512), same judgement for clear_pattern (container
   pattern previously bare TypeError).
3. Astronomical limit (10**400), window (1e308), bucket
   capacity/refill inf-window bare OverflowError. Limit/cost/window/
   bucket amount/window now bounded, fail-closed RateCountingError.
4. Resilience shell mutated config (rate=10**18, unit junk) bypassed
   judgement at use, refill astronomical = unlimited. Live config
   re-judged at every use via RateLimiterConfig judgement.

Guards: tests/test_ratelimit_check_20261227.py red 5 -> green 5.
Stock bad rows untouched (not rewritten/deleted; Hughes-approved
deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree, Windows,
real accounts. Local regression subset reds are sparse-tree missing
modules (src.company_space/sidecar) + local tenacity stub, labelled.
