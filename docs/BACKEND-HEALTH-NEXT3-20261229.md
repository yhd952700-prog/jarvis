# Backend health-next3 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
be25c-venv, resident 19052 untouched (200 throughout). CI not green:
no cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before: health 200 at 35.5s @load~7.5, ready mark 30.91s.
  Largest lifespan deltas before yield: secrets/JWT/RBAC +5.30s
  (contains integration-registry bootstrap, 27 adapter classes)
  and executor-fence segment +3.71s (contains legacy .env
  model-config migration). Both segments are fail-open and
  non-gating: adapters connect on demand (create_and_register
  honestly KeyErrors before bootstrap lands), migration is an
  enhancement, never a boot precondition.
- Cut: both deferred under lazy routes to background threads
  waiting for routes_start_event (60s timeout fallback), with
  honest deferred/completion startup marks. Default (lazy off)
  synchronous unchanged. Auth core (api keys / JWT / identity),
  master-key ACL check and the executor fence itself stay
  synchronous -- guard test pins that.
- After: health 15.7s, ready mark 11.96s; secrets segment
  5.29s -> 0.70s, fence segment 3.71s -> 1.20s on the yield path.
  Entry/import also ran warmer, so absolute before/after is
  cache/load-confounded -- stated, not spun. Background
  completion marks for both segments present in /v1/startup.
- Blind draw fresh data: health 12.4s, ready mark 8.59s, both
  deferred+completion marks present, 19052 stayed 200.
- routes_failed=true in all three probes: sparse tree lacks
  installer/assets + ui2-clean disclosure files, egress registry
  judge requires disclosed_in files to exist, deferred route
  registration fails honestly and health exposes it. Sparse
  artifact, not a production-tree verdict; full-tree route
  completion unverified here.
- Guards: test_backend_health_next3_guards red 2 -> green 3;
  health-next2/next/159/52 neighbours green (12 total).
  Narrow `--noconftest`, CI terminal unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start, real
cutover, Windows real machine, Hughes visual check, full-tree
routes_loading=false.
