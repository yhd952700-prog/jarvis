# Closure next2 — empty deprecated router shells deleted (2026-12-29)

proof36-43 migrated/deleted every deprecated route (openapi deprecated
22->0), but eight empty `APIRouter(..., deprecated=True)` shells stayed
defined and mounted in `src/gateway/main.py` with zero routes each:
`build_fleet_router` (ai/fleet_status), `build_pump_router`
(ai/resident_pump), `router` in gateway a2b/a3s/a3m/account_erasure,
`accounts_router` in gateway data_portability/e11_capabilities.

Deleted: the eight shells, their `__all__` entries, the now-unused
a2b APIRouter import, and the eight mounts in main.py. Formal routers
carrying real routes (me/upgrade/owner/chat/knowledge/memory/privacy)
unchanged. Guard: `tests/test_closure_next2_guard.py` (src-wide zero
deprecated APIRouter + shells/mounts gone + formal kept), red 2 ->
green; neighbours proof40-43 + closure guards 18 passed
(--noconftest, CI terminal unverified).

Half-finished labelled: merged local only, not pushed public, CI
unverified -- not repayment. Old four still owed.
