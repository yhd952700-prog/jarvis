# Probation check 2026-12-26

Scope: probation gate (`src/ai/probation.py`, TS judgement core
`sidecar/src/probation-gate.ts`) and its two dispatch callers
(`src/gateway/ai_management.py::_employee_probation_gate`,
`src/ai/pump_binding.py::build_probation_gate`).

## Defect found and fixed: persist failure swallowed on dispatch

`check_dispatch` mutates the probation record when it submits an
approval or consumes an approved slip (`mutated=True`). Both dispatch
callers swallowed the persistence failure of that mutation and still
followed the verdict:

- ai_management logged `employee_probation_persist_failed` and
  proceeded -- an allowed (slip-consuming) dispatch ran even though
  the consumption was never persisted. On reload the slip reads
  unconsumed again: replay of the same approval for another dispatch.
- pump_binding's default saver swallowed the error the same way, and
  the gate returned `allow=True`.

The decide path already fails closed on persist failure (F3 rollback);
dispatch now matches:

- ai_management raises `GoalWorkError(503, "probation_persist_failed")`.
- pump gate returns `allow=False, reason="probation_persist_failed"`
  (item deferred, executor never invoked); the default saver raises
  instead of swallowing.

## Checked, no change

- Three-state ladder, streak/promotion, rejection reset, manual
  demote reset, high-risk deny on probation, supervised normal allow:
  TS core judgement, covered by `tests/ai/test_probation_trial.py`.
- Legacy/corrupt record reads as promoted (documented, no retroactive
  demotion of existing Bots).
- Bogus/consumed/invisible approval slips stay invalid
  (assign-verify 2026-12-26).
- Core unavailable fails closed (no local fallback judgement).

## Residuals registered, not fixed here

- Approved dispatch slips have no expiry and are not bound to a
  specific task text; a slip approved for one dispatch can be
  presented for a different dispatch until consumed once. Binding or
  expiry is a product decision for a later batch.
- `pending` entries are never pruned (history is capped at 100);
  long-lived Bots accumulate decided entries in the record.
- Repeated unapproved dispatch on the ai_management path submits a
  fresh approval each time (pump path caches one outstanding slip).

Tests: `tests/test_probation_check_20261226.py` (red first, then
green). `--noconftest` under host load; CI terminal is final proof.
Unverified: real-model task-to-delivery, CI terminal, resident old
tree does not contain this fix.
