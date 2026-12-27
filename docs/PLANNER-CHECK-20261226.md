# PLANNER-CHECK 2026-12-26

Scope: gateway plan steps (`src/gateway/plans.py` create/amend
step validation) and the planner-contract adapter
(`src/ai/planner_contract.py`). Structured-output plan
validation (validator-check) and TS plan-steps semantics
(dual155, roles/risk/codes sole authority) were not redone;
probes first proved each defect. Sole authority:
`src/common/planner_value.py` (delegates text judgement to
`validator_value`).

## True defects fixed
1. Step text repr ride: list/dict/bool/int title, what,
   assignee, risk, bot_id, tool, expected_impact and
   rollback_note str()-ified (`"['evil']"`, `"True"`, `"123"`)
   and stored; newline/huge text rode. Now judged bounded
   single-line text, containers never repr, shape garbage
   refused 422 `bad_step_shape` (never a raw 500).
2. False-flag ride: `reversible="false"` and
   `approval_required="false"` read True. Now true bool or
   0/1 only (existing 0/1 callers preserved).
3. Targets unbounded: 200 entries / 5000-char entries rode.
   Now at most 64 bounded labels, TS `bad_targets` code kept.
4. Whitespace-only plan title/goal passed min_length then
   stripped to an empty stored plan; amend accepted empty
   title/goal. Now nonblank judged and stored stripped.
5. Contract adapter: a bare capability string split into
   single characters, a bare requirement string likewise;
   garbage capability/requirement shapes crashed or rode;
   non-dict task inputs crashed AttributeError; a
   falsy-but-present required input (`path=0`) read as
   missing. Now a bare string is one entry, garbage refuses
   with PlannerContractError, 0/False count as supplied.

Residual: stored bad rows are not rewritten (deleting data
needs Hughes approval); unknown step keys (approval_id,
space_id) remain dropped, never stored.

## Continuation c (2026-12-27, dual contract residual faces)

Scope: dual-engine planner-contract
(`src/dual_engine/planner_contract.py`) and plan-steps
(`src/dual_engine/plan_steps.py`) envelope/build/unwrap/
transport/sidecar/judge shapes. Gateway step/contract
adapter, gateway plans and LLM decomposer faces not redone;
probe first proved each defect. Judgement extends sole
authority `src/common/planner_value.py`, delegating to
`failure_value` (no second copy).

True defects fixed:
1. Container space `str()` repr (secret) into the IPC
   envelope, unbounded length. Now bounded single-token
   judged space, garbage reads `global_legacy`.
2. Unhashable method crashed `build_request`, bare-string
   params crashed, secret-named params rode into the
   request, unknown method echoed. Now judged method/params
   fail-closed with no echo, secret keys dropped.
3. Non-mapping response/error crashed `unwrap_response`;
   container error name/message repr rode into the raised
   error, refusal params unjudged. Now judged error parts,
   neutral defaults, legit refusal stays typed.
4. Transport/sidecar exception raw text (secret) echoed;
   non-mapping sidecar outcome crashed; container
   space/method/params rode the sidecar call. Now only the
   exception type name, malformed outcome fail-closed,
   judged sidecar payload. `judge()` params likewise judged.

Verification: guards `tests/test_planner_check_c_20261227.py`
red 7 -> green 7 passed; regression planner/plan guards +
dual planner/plan-steps contracts 34 passed
(`--noconftest`, high load; CI terminal authoritative).
Ruff F,E9 and premerge-gate recorded in journal.

Residual: stock bad rows cleaned on read only, not rewritten
or deleted (Hughes approved deletion only with backup +
list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
sidecar judgement/accounts.

## Continuation d (2026-12-27, intel evaluate-plan adapter)

Scope: dual-engine intel evaluate-plan
(`src/dual_engine/intel_evaluate_plan_judgement.py`)
envelope/build/unwrap/transport/sidecar/judge shapes.
Planner-contract/plan-steps (continuation c), gateway
plans and LLM decomposer faces not redone; probe first
proved each defect. Judgement reuses sole authority
`src/common/planner_value.py` (delegates `failure_value`).

True defects fixed:
1. Container space `str()` repr (secret) into the IPC
   envelope, unbounded length. Now bounded single-token
   judged space, garbage reads `global_legacy`.
2. Unhashable method crashed `build_request`, bare-string
   params crashed, secret-named params rode into the
   request, unknown method echoed. Now judged
   method/params fail-closed with no echo, secret keys
   dropped, typed facts preserved.
3. Non-mapping response/error crashed `unwrap_response`;
   container error name/message repr rode into the raised
   error, refusal params unjudged. Now judged error parts,
   neutral defaults, legit refusal stays typed with
   cleaned params.
4. Transport/sidecar exception raw text (secret) echoed;
   non-mapping sidecar outcome crashed; container
   space/method/params rode the sidecar call. Now only the
   exception type name, malformed outcome fail-closed,
   judged sidecar payload, garbage request never reaches
   the sidecar. `judge()` params likewise judged.

Verification: guards `tests/test_planner_check_d_20261227.py`
red 6 -> green 6 passed; regression planner guards +
dual intel evaluate-plan 23 passed (`--noconftest`, high
load; CI terminal authoritative). Ruff F,E9 and
premerge-gate recorded in journal.

Residual: stock bad rows cleaned on read only, not rewritten
or deleted (Hughes approved deletion only with backup +
list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
sidecar judgement/accounts.
