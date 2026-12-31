# Backend health 159s root cause (2026-12-29, line 3)
Isolated 19053, /tmp data, no real keys, JARVIS_LAZY_ROUTES=true, be25c-venv, resident 19052 untouched.
Before: health 200 at 86.2s (load ~6-8), ready stage 81.85s. Stage deltas: production alert rules 26.47s, execution->alert binding 10.23s, executor fence 7.41s, all synchronous pre-yield in lifespan; uvicorn serves health only after lifespan startup completes. At rehearsal load 8-10 this scaled to 159s.
Fix: alert binding + production rules (idempotent, fail-safe, non-gating) moved to background thread jarvis-lazy-alerts when lazy routes enabled; default off unchanged. Executor fence stays synchronous (security, pre-kernel).
Also: deferred route failure now sets routes_failed, exposed in /v1/health with degraded status (was silently routes_loading=false on failure, found via sparse missing error_types.py).
After: health 200 at 52.2s at load ~8.9, ready stage 37.28s, routes_loading=true/routes_failed=false honestly exposed while routes complete in background.
Unverified: CI terminal, full conftest, low-load cold start, real cutover, Windows, Hughes visual. CI not green = no cutover. Estimate 2026-12-31 to 2027-01-02 unchanged.
