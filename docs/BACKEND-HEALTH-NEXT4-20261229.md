# Backend health-next4 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
be25c-venv, resident 19052 untouched (200 throughout). CI not green:
no cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before (two probes): health 200 at 17.3s / 14.2s @load~9-11,
  ready marks 11.88s / 9.52s. Lifespan-entry delta (uvicorn.run
  mark -> lifespan mark) 1.28s / 0.92s contains D-1 nonblocking
  worker install (must stay synchronous before any request),
  probe-pool warm (4 Thread.start on the loop thread) and
  ``await warm_default_executor()`` (barrier gather awaited before
  yield). Warming is fail-open, never a boot precondition.
- Cut: under lazy routes probe-pool warm runs in thread
  ``jarvis-lazy-pool-warm`` and default-executor warm is a task,
  not awaited pre-yield, with honest startup mark
  线程池预热延后后台（lazy）. Default (lazy off) synchronous/awaited
  unchanged. D-1 install stays synchronous; guard pins order.
- After (fresh /tmp data, blind draw): health 200 at 22.7s,
  ready mark 17.07s, deferred-warm mark present, 19052 stayed
  200. Load/cache confounded (entry-import and fence deltas also
  inflated this run) -- absolute before/after NOT claimed as
  improvement; the yield-path await is removed by construction
  and guard-pinned.
- Guards: test_backend_health_next4_guards red 2 -> green 3;
  health-next3/next2/next/159 neighbours green (13 total).
  Narrow `--noconftest`, CI terminal unverified. Ruff F,E9 clean.
- Quota: recycled merged-clean health-next/next2/next3 +
  beauty b317/b318 worktrees (branches retained) to check out.

Unverified: CI terminal, full conftest, low-load cold start, real
cutover, Windows real machine, Hughes visual check, full-tree
routes_loading=false.
