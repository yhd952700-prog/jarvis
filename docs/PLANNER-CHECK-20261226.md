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
