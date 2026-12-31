# PROBATION-CHECK-C 20261227

Scope: probation verdict-backfill residual surface. probation-check
(persist fail-closed), probation-check-b (decide/list/set_state input
shapes) and binding-check (pump gate verdict) already judged; this
batch probes the TS-core verdicts applied by `src/ai/probation.py`
(authorize/decide/execute/dispatch/set_state/state_view/normalize/
classify/new+legacy record/required_streak), temp dirs, fake secrets.

## True defects (probe-proved)

1. **Tampered verdict allowed probation actions**: `decision="allow"`
   on probation allowed; an unknown decision fell through to allow;
   container reason/risk rode into the response.
2. **`allowed="false"` executed**: execute_approved ran the function
   on a truthy string verdict.
3. **Tampered promotion landed**: decide applied container
   `promoted_to`/fake counters/history drops, crashing after the
   workflow decision had already landed.
4. **Dispatch/state-view fake promoted**: consume verdict rewrote the
   record to promoted with 999 counters; unknown dispatch action fell
   into the submit path; state_view rode fake level/streak/pending.
5. **Record/scalar verdicts unjudged**: new_record returned a promoted
   record with an extra secret key; classify returned a container
   risk and accepted a high->normal downgrade; required_streak
   crashed on `"false"` and accepted 999; non-dict verdicts crashed.
6. **Fact extraction rode secrets/hooks**: container state/origin
   crossed IPC verbatim (secret inside) and its repr rode the record;
   evil str subclasses kept their hooks; container bot id str()-ified
   into the state view.

## Fix

- Sole authority `src/common/probation_value.py`:
  `probation_verdict_or_none(method, params, verdict)` refuses any
  verdict shape the TS core never sends for the staged facts (exact
  key sets, decision/reason/risk combos consistent with state+risk
  facts, counter/promotion transitions reconciled, history drops
  reconciled, execute/dispatch allowed only on valid-slip facts,
  record fields reconciled with normalize facts). Mirrored constants
  (levels, required streak, high-risk tokens, history limit) fail
  closed on drift. TS core untouched, still sole judgement authority.
- `src/ai/probation.py`: `_judge` validates every verdict and raises
  `ProbationGateContractError` before any caller applies it (decide
  verdict judged before the workflow decision, as before);
  `_json_fact` exact types only, containers travel as type markers,
  oversize text bounded; `_key_of` never str()-ifies containers;
  record/entry/action shapes exact-type.
- `probation_value.action_or_none`/`record_containers_ok` exact types.

## Verification

- Guard `tests/test_probation_check_c_20261227.py` red 6 -> green 6.
- Narrow regression guard + probation-check + b + dual probation
  gate **20 passed**, trial **13 passed** (`--noconftest` high-load
  label; terminal state is CI's). True TS core verdicts pass the
  validator on every exercised path.
- Stock bad rows: read-side cleaned/skipped, not rewritten or
  deleted (Hughes approved deletion; backup + list + CI-green round
  required, no data deleted here).
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real accounts.
