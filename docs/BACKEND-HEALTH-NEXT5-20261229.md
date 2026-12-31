# Backend health-next5 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
resident 19052 untouched (200 throughout). CI not green: no
cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before probe 1 (tools-venv, wrong venv admitted): health 200 at
  31.0s @load~12, ready mark 24.0s.
- Before probe 2: **lifespan crashed** -- identity manager
  initialize -> kernels init/shutdown judgement ->
  ensure_default_supervisor raised "sidecar warming up (lazy
  routes)" because identity init was the first judged call and
  warmup had not been triggered earlier. Import-time judged calls
  may fail closed fast (read defaults); a state-transition
  verdict must neither be fabricated nor crash boot on a warmup
  race.
- Cut: ``ensure_default_supervisor(wait_for_warmup=True)`` waits
  bounded (180s, cancel-aware) for lazy warmup to finish, then
  takes the normal ensure path. Default stays fast fail-closed.
  Only the kernels init/shutdown judgement transport opts in.
- After probe (be25c-venv, fresh /tmp data, blind draw): health
  200 at 16.7s @load~9, ready, 19052 stayed 200. One after-probe
  on tools-venv hung past 240s (missing tenacity/requests_toolbelt,
  deferred routes failed) -- wrong venv, admitted, not a product
  result. Absolute before/after NOT claimed (venv/load differ);
  the crash race is removed by construction and guard-pinned.
- Guards: test_backend_health_next5_guards red 3 -> green 3;
  health-next4/next3/next2/next neighbours green (14 total).
  Narrow `--noconftest`, CI terminal unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start, real
cutover, Windows real machine, Hughes visual check, full-tree
routes_loading=false.
