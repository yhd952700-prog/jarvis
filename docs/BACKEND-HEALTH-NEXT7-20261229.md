# Backend health-next7 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
resident 19052 untouched (200 throughout). CI not green: no
cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before probe: ready mark 17.63s, core-ready mark 24.11s
  (delta 6.48s), health 200 at 27.6s. On that yield path sat
  the missed-routines digest: synchronous ``src.tasks.routines``
  import (1.30s isolated) plus store scan, wrapped fail-safe
  ("digest failure must not block gateway start") -- a pure
  notification summary with on-disk dedupe claim, never a boot
  gate.
- Cut: under lazy routes the digest runs in background thread
  ``jarvis-lazy-missed-digest`` after the lifespan-ready event
  (60s timeout fallback), completion marked in /v1/startup
  stages. Default (lazy off) stays synchronous. Boot self-check
  (feeds /v1/startup.startup_check) and executor fence stay
  synchronous, guard-pinned.
- After probe (fresh /tmp data, blind draw): ready mark 17.59s,
  digest-deferred mark 18.18s, core-ready 18.19s (ready->core
  delta 0.60s), digest completed in background at 21.85s,
  health 200 at 21.7s, 19052 stayed 200. Load differed between
  probes; absolute health improvement NOT claimed -- the
  yield-path segment removal is the evidence.
- Guards: test_backend_health_next7_guards red 2 -> green 3;
  health-next5/next4/next3/next2/next/52/159 neighbours green
  (21 total). Narrow ``--noconftest``, CI terminal unverified.
  Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start,
real cutover, Windows real machine, Hughes visual check,
full-tree routes_loading=false.
