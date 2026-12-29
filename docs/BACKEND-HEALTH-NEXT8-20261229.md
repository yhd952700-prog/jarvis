# Backend health-next8 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
resident 19052 untouched (200 throughout). CI not green: no
cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before probe: ready mark 15.16s, core-ready mark 16.02s
  (ready->core delta 0.86s), health 200 at 19.4s. On that yield
  path sat the startup-check emit: synchronous imports of
  conversation_store / model_hub.store / console_static plus
  writability probes, wrapped fail-safe ("自检失败不能影响服务")
  -- a diagnostic log line feeding /v1/startup.startup_check,
  never a boot gate. Entry-path portalocker->redis chain
  (0.6-0.75s isolated) and executor fence (1.27s segment) were
  measured and deliberately NOT cut: the instance lock must be
  held before bind, the fence is a security gate.
- Cut: under lazy routes the startup-check emit runs in
  background thread `jarvis-lazy-startup-check` after the
  lifespan-ready event (60s timeout fallback), completion
  marked in /v1/startup stages, startup_check still populated.
  Default (lazy off) stays synchronous. Executor fence stays
  synchronous, guard-pinned.
- After probe (fresh /tmp data, blind draw): ready mark
  10.03s, startup-check-deferred mark 10.05s, core-ready
  10.06s (ready->core delta 0.02s), startup check completed
  in background at 13.92s, health 200 at 13.7s, 19052 stayed
  200. Load differed between probes; absolute health
  improvement NOT claimed -- the yield-path segment removal
  is the evidence.
- Guards: test_backend_health_next8_guards red 2 -> green 3;
  health-next7/next5/next4/next3/next2/next neighbours green
  (20 total). Narrow `--noconftest`, CI terminal unverified.
  Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start,
real cutover, Windows real machine, Hughes visual check,
full-tree routes_loading=false.
