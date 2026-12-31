# Backend health-next10 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
resident 19052 untouched (000 before probe after host restart,
200 after; not touched by this line). CI not green: no
cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before probe: health 200 at 29.3s, ready mark 24.50s,
  entry-import -> main segment 6.83s. In that segment
  port_auto_switch_enabled() went through env_flag ->
  bool_value sidecar judgement; isolated env_flag call
  measured 9.92s wall under load~10. A documented ``=0``
  off-switch for port stepping was spawning/waiting on the
  dual-engine sidecar before the port was even probed.
- Cut: port_auto_switch_enabled reads the env directly with
  the exact off word table (0/false/no/off/disabled), same
  precedent as _lazy_routes_enabled / startup_profile
  enable_from_env. Default ON (env_flag default=True):
  unset/empty/garbage/shadow spellings stay ON, never off;
  explicit ``=0`` still holds the injected port. Executor
  fence and auth core stay synchronous.
- After probe (blind draw seed 20261229): entry segment
  6.83s -> 2.80s, ready mark 21.53s, health 200 at 26.2s,
  19052 stayed 200. Load differed between probes; the
  removed segment is the evidence.
- Guards: test_backend_health_next10_guards red 2 -> green 3;
  health-next9/next8/next7/next5/next4/next3/next2/next
  neighbours green (26 total). Narrow `--noconftest`, CI
  terminal unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start,
real cutover, Windows real machine, Hughes visual check,
full-tree routes_loading=false.
