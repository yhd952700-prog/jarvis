# Middleware check — 2026-12-27

Residual middleware shapes not covered by gateway-check a/b/c or
throttle-check: `http_limits` JSON/preflight guards and the
`rate_limiter` Rate/Global middleware verdict, scope and send-header
shapes. Timing/load-shed/body-limit surfaces already judged in
`gateway_value` were not redone. Probe first, true defects only.

## Defects fixed (judgement in sole authority `src/common/gateway_value.py`)

1. Unhashable method crashed JsonBodyGuard/BodyPreflight on
   `method not in frozenset`. Now `guard_method` judged label.
2. Non-dict scope crashed Rate/Global middleware on `scope.get`.
   Now `scope_or_none` passthrough; log paths are `path_label`.
3. Preflight route cache key was `(str(method), str(path))`:
   container repr (secret included) in an unbounded cache. Now
   `route_cache_key` judged labels only, garbage uncached, cap 4096.
4. `_required_labels` crashed on garbage `model_fields` and rode a
   container alias repr into the 422 body. Now dict-only, callable
   `is_required() is True`, `field_name_label` bounded text.
5. Rate verdict fake-allow: `allowed="false"`/`1` passed the
   middleware; garbage info crashed the 429 log `int(info.get())`.
   Now `rate_verdict` only true True allows, `info_count` bounded;
   garbage send message/headers pass raw instead of crashing.

## Verification

- Guard `tests/test_middleware_check_20261227.py`: red 5 -> green 5.
- Regression gateway-check c + gateway-check 20261226:
  10 passed, 2 failed (`test_body_limit_*`) -- both red on clean
  integration before this batch (stash-verified), not introduced
  here. `--noconftest` under load; terminal state is CI.
- ruff F,E9 clean on touched files.

Stock bad rows untouched (not rewritten/deleted; Hughes-approved
deletion needs backup + list + CI-green round). Unverified: CI
terminal, full conftest, resident old tree, Windows real machine,
real account traffic.
