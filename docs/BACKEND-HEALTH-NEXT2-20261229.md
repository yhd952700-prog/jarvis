# Backend health-next2 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
be25c-venv, resident 19052 untouched (200 throughout). CI not green:
no cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before: health 200 at 26.4s @load7.8, ready mark 21.43s. Largest
  lifespan delta: legacy-memory segment +4.76s (13.78->18.54),
  kernel initialize_all segment +0.70/+0.91s, all synchronous
  before yield.
- First cut (defer legacy-memory only) measured honestly: segment
  4.76s -> 0.19s but the heavy import chain shifted to the
  kernels._registry import (+4.91s) -- net nothing. Owned.
- Final cut: both segments deferred under lazy routes. Legacy-memory
  migration is idempotent, lock-guarded, fail-open, retried on first
  memory access (account_memory._connect). Kernel lifecycle drive
  report lands in background; until then /v1/ready kernels check is
  honestly unhealthy (report missing), /v1/health stays liveness.
  Both threads wait for routes_start_event (set just before yield,
  60s timeout fallback). Default (lazy off) synchronous unchanged.
  Shutdown imports shutdown_all locally (no lifespan-scope name).
- After: deferred segments total 0.18s on the yield path (was
  6.37s); ready mark 22.09s @load9.9 vs 21.43s @load7.8, health
  27.6s vs 26.4s -- load higher, absolute comparison inconclusive,
  stated not spun. Background completion marks for both segments
  present in /v1/startup; routes_loading=true honest at health.
- Guards: test_backend_health_next2_guards red 2+1 -> green 3;
  health-next/health159/health52 neighbours green (9 total).
  Narrow `--noconftest`, CI terminal unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start, real
cutover, Windows real machine, Hughes visual check.
- Blind draw fresh data: ready mark 16.43s, deferred segments
  0.04s; probe flaw owned -- previous probe shutdown still held
  19053, gateway auto-switched to 19054, probe polled 19053 and
  timed out. Not a gateway hang; 19052 stayed 200.
