# Interrupt check (2026-12-27)

Scope: residual interrupt surfaces — TurnCancelToken/TurnCancelled/
_iter_with_cancel, jarvis _cancelled + serialized_turn lock wait,
gateway _stream_with_cancel, team_store mark_interrupted/cancel/reject
reason. Governance register_inflight and failover cancel_mode/
is_cancelled already judged, delegated not redone. Probe first.

Defects (new sole authority `src/common/interrupt_value.py`,
delegating failover_value):
1. `cancel(mode=container)` stored verbatim; TurnCancelled reason
   container rode along. Now judged single-line mode.
2. `bind_closer` accepted non-callables and unbounded closers
   (10000 probed). Now callable-only, capped 64.
3. `_iter_with_cancel` garbage token crashed AttributeError;
   jarvis/gateway `cancelled` container truthy read as cancelled
   (false interrupt). Now only true `True` interrupts.
4. Gateway finally `cancel_token.cancel()` unguarded. Now callable
   check + swallowed, never masks original exception.
5. Team cancel/interrupt container reason saved as error verbatim
   (repr/secret ride to ledger/frontend). Now judged reason text
   with human default.

Verification: guard red 5 then green 5 passed; with timeout guard
10 passed (`--noconftest`, high load; terminal by CI); ruff F,E9
clean. Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real client-disconnect E2E.
Stored bad rows read-cleaned only, not rewritten (deletion needs
Hughes approval).
