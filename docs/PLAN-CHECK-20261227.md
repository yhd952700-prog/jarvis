# PLAN-CHECK 2026-12-27

Scope: gateway plans residual faces (`src/gateway/plans.py`
request text, dispatch stamp, blocked/resolved emit, stored-row
view/amend/complete/cancel, linked-approval error, audit trail).
Planner-check step/contract faces and step-check store shape
already judged, not redone. Probe first; stock bad rows cleaned
on read, never rewritten or deleted (Hughes approved deletion
only with backup + list + CI-green round).

Judgement extends sole authority `src/common/planner_value.py`
(delegates `step_value`, `validator_value`, `log_value`).

True defects fixed:
1. Request text rode: newline plan title, newline bot_id,
   control-char comment/status accepted and stored/audited.
   Now title/status/bot_ref single-line judged, goal/comment/
   reason/note multiline body judged.
2. Dispatch stamp echoed garbage: container bot_ref repr
   (secret) and 5000-char ref rode into the 422 message. Now
   judged ref, garbage refused `bad_bot_ref` with no echo;
   blank still unassigned, unknown judged name still
   `unknown_bot`.
3. Blocked emit crashed/lost or rode: garbage step n crashed
   int() (event lost), container note/title str()-ified into
   the event. Now judged emit facts only, garbage does not emit.
4. Tampered stored row crashed/rode: version text crashed
   amend 500, title newline/secret and version rode in view,
   approval expires garbage crashed get/step view 500, comment
   control chars rode. Now plan/approval row views judged,
   version garbage reads 1, expires garbage remaining None.
5. Empty-steps plan completed fake-success 200; stop report
   read raw steps. Now empty steps complete 409, cancel/stop
   report/step status read step_value-cleaned steps
   (reversible "false" never rollbackable).
6. Linked-approval StoreError garbage status/code/message
   could crash int() or ride; audit-trail details rode raw.
   Now judged error view and bounded-JSON audit event view
   (secret-named keys dropped).

Verification: guards `tests/test_plan_check_20261227.py`
red 5 + emit-ride assertion -> green 6 passed
(`--noconftest`, high load; CI terminal authoritative).
Regression planner guards + r6 amend + plan guards 12 passed
with temp AUDIT_DB_PATH; r6 routine cases fail pre-existing
missing croniter under --noconftest. Ruff F,E9 and
premerge-gate recorded in journal.

Residual: stock bad rows cleaned on read only, not rewritten
or deleted. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real bot dispatch accounts.
