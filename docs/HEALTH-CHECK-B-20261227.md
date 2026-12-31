# HEALTH-CHECK-B 2026-12-27

Scope: health residual shapes not yet judged —
`src/security/persistence_health.py` (verdict/loss/mixin) and
`src/gateway/system_health.py` (cpu/memory/disk/port/readiness
cache/uptime). Dual health contracts (health_value), gateway
health/health_check/summary (heartbeat/monitor/summary), libs
health, cli health already-judged surfaces not redone. Probe
first, all defects reproduced.

## Defects
1. Persistence verdict documented never-raises but `int()` crashed
   on None/str/container/NaN/inf counters; `"7"`/`True` coerced
   into a verdict. Now garbage counter shape reads TRUNCATED
   (alerting), documented negative rollback clamp preserved.
2. `unaccounted_loss` did not clamp negative dropped/buffered,
   inflating reported loss past the identity (10,-5,3 -> 12).
   Now clamps like the verdict; garbage reads 0.
3. Mixin `len()` on str/dict buffer faked a held count, int
   buffer / tampered lock crashed. Now tampered shape reads
   TRUNCATED, telemetry never crashes.
4. System health: tampered cpu/memory pair (NaN/250/str) rode
   into the payload as illegal JSON / fabricated percent; disk
   used>total read 250%, str total crashed, data_dir failure
   500ed the endpoint. Now per-side judged, unavailable -1.0.
5. Gateway port: unbounded file read, Unicode digits accepted
   by int(), data_dir failure crashed. Now bounded ASCII-digit
   judged, env/8080 fallback.
6. Readiness cache tamper: container `at`/`seq` crashed,
   container status repr (incl. secret) returned as
   gateway_status. Now judged moment/seq/status, degraded.
   Uptime from tampered process start judged likewise.

## Authority
Extended sole authority `src/common/health_value.py`
(judged_health_counter / judged_percent_or_unavailable /
judged_disk_usage / judged_gateway_port / judged_cache_* /
judged_uptime_seconds); no second copy.

## Verification
Guard `tests/test_health_check_b_20261227.py` red 7 -> green 7;
regression guard + health-check + system-health-degrade +
crypto-audit 57 passed (`--noconftest`, high load, CI terminal
authoritative); ruff F,E9 clean.

Residual: stored bad rows untouched (Hughes approved deletion;
backup + list + CI-green round required, not done here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, true host measurements under load.
