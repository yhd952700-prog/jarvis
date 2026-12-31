# HEALTH-CHECK 2026-12-27

Scope: dual-engine health contracts residual shapes —
`src/dual_engine/health_judgement.py` (judge/probe/history)
and `src/dual_engine/life_health_remind_judgement.py`
(health_remind) envelope/build/unwrap/transport/sidecar,
plus remind `judge()` params and refusal params. Gateway
health / health_check / health_summary already-judged
surfaces (heartbeat_value/monitor_value/summary_value)
not redone. Probe first, all defects reproduced.

## Defects (both contracts)
1. Container `space_id` via `str()` put repr (incl. secret)
   into the IPC envelope; 100k-char space accepted.
   Now bounded single-token judged, garbage reads
   `global_legacy`, sidecar never reached on garbage.
2. Unhashable method crashed `build_request`; bare-string
   params crashed; secret-key params rode into the request
   (and remind refusal record). Now judged fail-closed,
   neutral error, secret keys dropped.
3. Non-mapping response crashed `unwrap_response`;
   container error name/message repr echoed. Now judged
   neutral parts; genuine typed refusal preserved.
4. Transport/sidecar exception text (incl. secret) echoed;
   non-callable transport untyped; non-mapping sidecar
   outcome crashed; container space/method/params rode
   into the sidecar call. Now type-name only, malformed
   outcome fail-closed, judged op/payload.

## Authority
New sole authority `src/common/health_value.py`
(judged_health_space/method/params, health_error_parts),
delegating `failure_value`; no second copy. TS cores keep
all health semantics; no verdict fabricated locally.

## Verification
Guard `tests/test_health_check_20261227.py` red 9 → green
9; regression guard + dual health judgement + dual life
health remind 16 passed (`--noconftest`, high load,
CI terminal authoritative); ruff F,E9 clean.

Residual: stored bad rows untouched (Hughes approved
deletion; backup + list + CI-green round required, not
done here). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, true sidecar
judgement.
