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


## Continuation b (LLM decomposer residual faces)

Scope: `src/ai/llm_decomposer.py` roster / capability-provider /
space / deterministic-executable / goal-metadata / raw-redaction
faces. Gateway plans and planner step/contract faces not redone.

Judgement extends sole authority `src/common/planner_value.py`
(`roster_employee_or_none`, `capabilities_or_none`,
`space_ref_or_invalid`).

True defects fixed:
1. Roster bare-string capabilities/agent_ids split into single
   characters; container name/role/caps/agent repr (secret) rode
   into the model prompt; unbounded rows/fields. Now judged
   rows (bare string one entry, garbage row dropped whole so a
   garbage capability list never reads as a generalist), roster
   capped.
2. Capability provider bare string split into characters;
   container entries crashed introspection into fallback. Now
   judged labels, garbage entries dropped.
3. Container space_id repr-ified; garbage space now reads an
   invalid sentinel the structured-output validator refuses
   (fail-closed, never blank-unchecked).
4. Deterministic-executable check crashed on non-dict inputs;
   garbage goal metadata crashed decompose; container goal id
   repr rode into logs. Now judged, metadata reset/guarded.
5. Raw-output redaction missed password/token/api_key forms and
   repr-ified containers. Now broader secret forms redacted,
   non-text raw reads empty.

Verification: guards `tests/test_plan_check_b_20261227.py`
red 4 -> green 4 passed (`--noconftest`, high load).
Regression plan-check + butler assignment/llm-chain 40 passed,
14 failed identical before/after (stash-verified pre-existing
--noconftest environment: missing json_repair / AUDIT_DB_PATH).
Ruff F,E9 clean; premerge-gate in journal.

Residual: stock bad rows cleaned on read only, not rewritten or
deleted. Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real model/accounts.

## Continuation c (structured-output plan residual faces)

Scope: `src/ai/structured_output.py` wrapper payload / evil
containers / task inputs / TaskPlan bound / agent prompt.
Gateway plans, LLM decomposer, planner step/contract faces
not redone. Probe first.

Judgement extends sole authority `src/common/planner_value.py`
(`plan_payload_tasks_or_none`, `plan_inputs_or_none`,
`plan_prompt_or_none`, delegating `validator_value`).

True defects fixed:
1. Wrapper scope claim ignored: `{"tasks": [...],
   "space_id": "evil"}` accepted under expected s1. Now
   wrapper scope fields judged, mismatch/container refuses
   whole, matching claim never propagated.
2. Evil dict/list subclasses crashed with raw secret echo.
   Now plain dict/list only, hooks never touched, neutral
   PlanValidationError.
3. Secret-named task inputs (api_key/password/access_token,
   nested) rode downstream. Now refused whole; token_count
   and ordinary inputs unchanged.
4. TaskPlan unbounded (10000 tasks). Now plain list capped
   at MAX_TASKS.
5. Agent system/user prompt garbage/unbounded rode to the
   provider. Now bounded multiline judged before import/call.

Verification: guards `tests/test_plan_check_c_20261227.py`
red 5 -> green 5 passed (`--noconftest`, high load).
Regression plan a/b/c 15 passed; structured+validator+c
34 passed / 2 skipped / 1 failed pre-existing missing
json_repair in tools venv (same class recorded plan-b).
Ruff F,E9 clean; premerge-gate in journal.

Residual: stock bad rows cleaned on read only, not rewritten
or deleted. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real model/accounts.
