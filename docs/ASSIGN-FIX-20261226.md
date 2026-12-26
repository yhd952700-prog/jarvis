# Assign fix — workbench Bot dispatch 404 (2026-12-26)

Connected-audit defect 1: unified DispatchForm posts the workbench
Bot id (`bot-*`, authoritative identity) as `agent_id` to
`POST /v1/goals/assign`; the backend only searched the legacy
employees registry by agent id (`<name>-a<i>`), so every
workbench-created employee 404'd and no task was created.

Fix (no identity dual-write, no probation weakening):

- `AIStateManager._resolve_workbench_bot_agent`: when the agent-id
  lookup misses, resolve the id as a workbench Bot visible in the
  viewer's subtree (invisible/unknown stays the same 404; archived
  Bot is an explicit 409). First dispatch ensures the execution
  employee with `employee_id` == Bot id (identity_mapping exact-ID
  match); a same-name legacy employee with a different stable id
  is an identity conflict and fails closed (404, no auto-merge).
  Pre-fix Bots are dispatchable the same way.
- `EmployeeStore.create_employee` / `hire_employee` accept an
  explicit `employee_id` for that bridge; default minting unchanged.
- `AssignTaskRequest.probation_approval_id`: new Bots are on
  probation (S3-1, every dispatch needs approval); the 409 named
  an approval id but assign had no field to retry with — dead end.
  The field now threads to `create_and_execute_goal`, so
  approve (`/v1/gate-approvals/{id}/approve`) + retry completes
  the loop. OpenAPI regenerated (also picks up three stale
  `maxLength: 2000` query caps from the query sweep).

Evidence: `tests/gateway/test_assign_workbench_bot_20261226.py`
(create Bot via API -> assign by Bot id -> probation 409 ->
gate-approve -> retry 201, assigned_employee_id == Bot id;
unknown bot id 404; archived Bot 409). `--noconftest` under host
load; terminal proof is CI.

Independent re-verify (assign-verify, same day): original 3 tests
re-run green on integration head containing this fix; added
`tests/gateway/test_assign_verify_20261226.py` covering what the
fix tests did not: bogus `probation_approval_id` still 409 (no
probation bypass), repeat dispatch reuses the single bridged
execution employee (no duplicate), another principal's Bot is
the same 404 as unknown (no existence leak), same-name legacy
employee with a different stable id fails closed 404 (no
auto-merge). `--noconftest` under host load; terminal proof CI.
Still unverified: real-model task-to-delivery, Space-bound Bot
dispatch, resident old tree (does not contain the fix).
