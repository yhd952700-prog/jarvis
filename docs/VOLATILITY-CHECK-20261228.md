# VOLATILITY-CHECK 2026-12-28

Scope: volatile audit-chain accountability residual shapes —
`src/security/persistence_health.py` (verdict/loss/mixin),
`src/security/hwm_counter.py` (durable counter file),
`src/security/audit_logger.py` stats snapshot. health-check-b
(garbage counters, str/dict buffer, negative clamp) and
legal-hold volatility disclosure (latent; persistence is an
owner/Hughes decision, unchanged) not redone. Probe first in
temp dir, all defects reproduced.

## Defects
1. Over-accounted chain read healthy: held+dropped exceeding
   epoch-written (held>hwm, fabricated buffer, rolled-back
   baseline, negative hwm with held) read EXPECTED_EVICTION.
   Now any broken identity either direction reads TRUNCATED;
   `unaccounted_loss` reports the excess magnitude instead of a
   healthy 0 beside the alerting verdict.
2. HWM load accepted bool (int subclass) and huge ints pinning
   TRUNCATED forever; duplicate JSON keys last-write-wins rolled
   999 back to 1. Now exact bounded judged counter (health_value
   authority), duplicate keys take the monotonic max.
3. HWM save poisoned the file: float/bool/huge `current` written
   verbatim (float reloads as 0 = silent rollback). Now garbage
   current never writes; evil/None lock raised out of save,
   breaking fail-open audit writes — now swallowed.
4. Mixin held count faked by set/frozenset/range/evil-list
   `__len__`. Now only exact deque/list/tuple ring buffers count.
5. Crypto stats computed health before the numbers under a
   separate lock acquisition; snapshot could contradict itself.
   Now one snapshot, one lock, verdict resolved from it.

## Verification
Guard `tests/test_volatility_check_20261228.py` red 4 -> green 5;
narrow regression health-check-b 7 + legalhold-b/volatility 12
passed (`--noconftest`, high load, CI terminal authoritative);
ruff F,E9 clean; tests zero deleted.

Residual: stored bad rows untouched (Hughes approved deletion;
backup + list + CI-green round required, not done here);
legal-hold registry still volatile in-process (disclosed latent).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, true multi-process HWM contention.
