# Probation check B 2026-12-26

Scope: `ProbationGate` write faces (`authorize` / `decide` /
`execute_approved` / `set_state`) and `check_dispatch` slip
handling. The three-state ladder, streak/promotion and
allow/needs_approval/deny judgement stay with the TS core;
persist-failure fail-closed was probation-check (same day);
slip expiry/task-binding and pending pruning remain registered
product residuals there, not silently changed here.

## Defects found and fixed (new sole shape authority `src/common/probation_value.py`)

1. `decide(approved="false")` was bool()-read as an approval:
   the workflow approved, the streak counted toward promotion.
   A non-bool decision now refuses (`invalid_decision_shape`),
   no workflow call, no counting, entry stays pending.
2. List approval_id crashed decide/execute/check_dispatch with
   TypeError (unhashable) before the workflow's own id judgement.
   Bad slip ids now read as missing/invalid, never crash.
3. List pending / string history containers crashed authorize
   *after* the approval was submitted (orphan approval; retry
   submits another) and crashed decide after the workflow
   decision landed. Containers are judged before any submit or
   decision.
4. List bot_key/summary was str()-ified into the approval
   subject/requester/action (`"['bot']"`), and summary, manual
   `by` and reason text were unbounded into pending/history/
   audit. Bot/approver are judged as principals, action is
   cleaned to bounded kind/risk/summary (extra payload keys
   dropped, never stored in the Bot record), reason goes through
   the existing reason authority. Garbage refuses fail-closed:
   authorize denies without submitting, set_state raises before
   any state change.

Checked, no change: consumed `"false"` already reads consumed
(TS execute judgement); self-approval/empty approver refused by
ApprovalWorkflow/owner_value; stored unknown entry status stays
undecidable; core unavailable fails closed.

Tests: `tests/test_probation_check_b_20261226.py` red 6, then
green. `--noconftest` under host load; CI terminal is final
proof. Unverified: real-model task-to-delivery, CI terminal,
resident old tree does not contain this fix.
