# EXECUTION-CHECK 2026-12-27

Scope: execution-kernel residual faces in
`src/kernels/execution/__init__.py` — ledger gate, idempotency
settle/replay, event attribution, result/error text, and
Goal/Task/ExecutionPlan/VerificationResult/ExecutionContext direct
construction shapes. Executor-check Action/ActionResult faces,
fence/journal, task/goal/plan gateway faces already judged, not
redone. Probes first proved each defect (temp directories only).
Judgement extends sole authority `src/common/executor_value.py`
(secret-key cleaning delegates `log_value.judged_jsonable`, secret
text delegates `redaction.contains_secret`/`redact_text`; benign
user text stays verbatim — full-width punctuation is not mangled).

## True defects fixed
1. **Ledger gate false-string bypass**: `journal_available="false"`
   or `1` bool()-read as a wired ledger, allowing hard side effects
   (network_bus etc.) with no idempotency ledger. Now only the true
   boolean True proves a ledger; container capability ids no longer
   repr-ride into advisories/errors.
2. **Settle/replay garbage**: `ok="false"` remembered a result,
   `timed_out="false"` kept the claim forever, container idempotency
   keys rode into the journal, replayed output carried secret-named
   keys verbatim. Now flags are true-True only, keys are bounded
   labels, payloads are secret-key cleaned.
3. **Attribution/result text**: non-dict goal metadata crashed
   `_event_agent_id`, `agent_claimed="false"` attributed work to an
   agent, unbounded/container ids rode into events, container/evil
   errors crashed or repr-rode (secret included) into user-visible
   text, source titles repr-rode. Now judged labels, bounded
   redacted error text, secret keys dropped before rendering.
4. **Goal/Task shapes**: container ids/metadata (secret) stored
   verbatim, garbage scope accepted, bare-string dependencies,
   non-dict inputs, garbage status, `agent_claimed="false"`,
   container assigned_agent/error stored. Now judged at
   construction: bare string is one dependency, garbage status
   reads pending, garbage scope reads L0, exact status text still
   accepted.
5. **Plan/Verification shapes**: garbage plan rows/status accepted,
   completed-id substring satisfied dependencies (`"dep1x"` read as
   `dep1` done), evil-eq task id matched any task, garbage verdict
   stored, NaN/999 scores rode into summaries, `"false"` replan
   flags read on. Now rows/status/verdict judged (garbage verdict
   reads UNVERIFIED, never success), scores finite-clamped 0..1,
   dependency satisfaction is exact-id only.
6. **ExecutionContext shapes**: bare-string completed/failed/retry
   sets, garbage result/checkpoint rows, inf deadline, garbage
   attempt counts widening the budget. Now label sets (bare string
   is one entry), typed result rows only, finite deadline, bounded
   counts with the historical default cap.

## Verification
Guards `tests/test_execution_check_guards.py` red 6 -> green 6.
Narrow regression guards + executor guards + task-result-text +
execution + action-idempotency + arm1 attribution 86 passed before
the redaction-verbatim fix, then guards+result-text 10 passed;
executor/execution/idempotency/arm1/failure-honesty/goal-cancel
85 passed, 2 xfailed, 1 red = pre-existing environment
(RestrictedPython missing in tools venv; stash对照 same red).
All `--noconftest` under host load, labelled; CI terminal is the
proof. Ruff F,E9 clean.

Residual: stored bad rows are cleaned on read/construction, not
rewritten or deleted (Hughes approved deletion only with backup +
list + CI-green round). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real account execution.
