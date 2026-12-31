# Backend health-next9 (2026-12-29, line 3)

Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true,
resident 19052 untouched (200 throughout). CI not green: no
cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.

## Evidence
- Before probe: first stage mark "进入 src.gateway 包" elapsed
  1.96s, ready mark 12.93s, health 200 at 17.0s. Between T0
  (startup_profile import) and that first mark sat
  enable_from_env() -> env_parse.env_flag -> bool_value
  sidecar judgement: isolated env_flag call measured 2.44s
  wall under load~4, gateway package import 2.88s. A
  diagnostic print flag was spawning/waiting on the
  dual-engine sidecar before uvicorn even imported.
- Cut: enable_from_env reads the env directly with the
  documented exact word table (1/true/yes/on), same precedent
  as _lazy_routes_enabled in main.py. Fail-closed default
  off; shadow/garbage spellings (e.g. "true"+ZWSP, fullwidth)
  now read OFF instead of canonicalizing to ON -- intentional
  for a diagnostic flag, guard-pinned. Executor fence and
  auth core stay synchronous.
- After probe (fresh /tmp data, blind draw seed 20261229):
  first mark 0.1ms, ready mark 8.70s, core-ready 8.75s,
  health 200 at 11.9s, 19052 stayed 200. Gateway package
  import 2.88s -> 0.32s isolated. Load differed slightly
  between probes; the removed segment is the evidence.
- Guards: test_backend_health_next9_guards red 2 -> green 3;
  health-next8/next7/next5/next4/next3/next2/next neighbours
  green (23 total). Narrow `--noconftest`, CI terminal
  unverified. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, low-load cold start,
real cutover, Windows real machine, Hughes visual check,
full-tree routes_loading=false.
