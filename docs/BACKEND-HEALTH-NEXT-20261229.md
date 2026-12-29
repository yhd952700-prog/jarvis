# Backend health-next (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
be25c-venv, resident 19052 untouched (200 throughout). CI not green:
no cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Probe flaw first run: `--port` arg ignored (port comes from PORT env),
  bound 8080, health probe timed out 240s. Owned, rerun with PORT=19053.
- Before: health 200 at 28.8s @load7.75. Profile run: ready mark
  26.65s, route-registration marks interleaved through lifespan --
  jarvis-lazy-routes thread starts in get_app and its imports compete
  for the GIL with synchronous lifespan stages gating health.
- Change: deferred route registration waits on
  `app.state.routes_start_event` (set in lifespan just before yield),
  60s timeout fallback so get_app-without-lifespan still registers.
  Default (lazy off) unchanged. routes_loading stays honest.
- After: health 200 at 37.9s @load10.52, ready mark 32.09s; load
  higher, absolute comparison inconclusive -- stated, not spun.
  Largest stage deltas then: key/JWT 8.03s, legacy-memory 7.16s,
  executor fence 5.39s (all load-inflated, gating, kept synchronous).
- Guards: test_backend_health_next_guards red 2 -> green 2;
  health52+health159 neighbours green; cold-start lazy guard 1 red
  pre-existing at HEAD (window assertion, verified on HEAD source).
  Narrow `--noconftest`, CI terminal unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start, real
cutover, Windows real machine, Hughes visual check.
- Blind draw fresh data: health 200 at 29.8s @load8.43,
  routes_loading true at health, false at 60.2s (deferred routes
  complete after yield, not lost). One warm rerun auto-switched to
  19054 (previous probe shutdown held 19053); profile ready 25.7s
  there -- probe flaw owned, not a gateway hang.
