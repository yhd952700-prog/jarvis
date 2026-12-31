# TTL-CHECK-C 20261227

Scope: TTL residual surface — chat dedup env/entry TTL and inbox
persistent-dedupe seen_at/now. ttl a/b, expiry a-d/sweep,
clock/timestamp/retention/purge/lease/grant/deadline judged
faces not redone. Probe temp dir only.

## Defects (probe-proven) and fixes
Judgement sole authority `src/common/ttl_value.py`
(`dedupe_seen_at` / `judged_now_or_raise` added; env judgement
reuses `env_ttl_seconds`).

1. Chat dedup env `nan` silently disabled the fingerprint window
   (0.0) and shrank idempotency TTL to 1s via max/min endpoints.
   Now garbage/NaN/inf falls back to shipped defaults, finite
   values clamp [0,300] / [1,86400]; explicit 0 still disables.
2. Chat dedup claim stored NaN/inf/container TTL; tampered
   completed entries pinned forever (inf/NaN) or crashed prune
   (container). Now garbage TTL runs without dedupe, prune drops
   garbage TTL/finish rows, capacity sort keys judged.
3. Inbox dedupe `seen_at` future/huge/string-future blocked
   replay forever; container seen_at kept live then crashed
   over-cap prune sorting and warmup float(). Now seen_at is
   bounded to now (anti-replay block lasts at most one TTL),
   prune normalizes the row for writeback, warmup returns judged
   key/seen only.
4. Inbox claim/commit/warmup/persist `now` NaN/inf/container/
   huge was stored as seen_at (eternal row) or crashed. Now
   judged epoch or neutral ValueError, garbage never rides.

## Verification
Guard `tests/test_ttl_check_c_guards.py` red 4 -> green 4.
Regression ttl a/b/c + dedup_sweep 15 passed / 1 env red
(cachetools missing in venv, pre-existing) `--noconftest`
high-load labelled, CI terminal authoritative. Ruff F,E9 clean.

Residual: stock bad rows read-normalized, not rewritten/deleted
in place (Hughes approved deletion; backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real accounts.
