# AUTOMATION-CHECK-C-20261227

Scope: automation residual consumption faces — gateway
automation status/observe/action error shapes, estop report,
shell decision/created/run outcome, approved-execute binding,
plus ShellDecision direct construction. Automation a/b,
terminal judgement body and contracts were already judged and
not redone. Probes only in a temp directory with a fake secret.
Judgement sole authority `src/common/automation_value.py`
(judged_shell_outcome; decision_open/clean_label/identity).

True defects fixed (probe first):
- ShellDecision allowed/deferred="false" were truthy
  downstream (deferred/executed), container
  reason/dangerous/risk/space repr-rode. Now direct
  construction normalizes: only true True, deferred wins,
  exact bounded redacted text, risk whitelist. Gateway
  re-judges: allowed only true True + reason ok + not
  deferred; deferred only true True + approval reason.
- _run_shell_command crashed on garbage outcome/result and
  container stdout/stderr repr-rode; returncode bool/str
  coerced. Now judged_shell_outcome fail-closed, exact int
  returncode, entry command/use_shell/dangerous/space judged.
  ShellRequest.use_shell is StrictBool ("yes"/1 refused).
- _resolve_shell_space crashed on garbage space rows and
  repr-matched container ids. Now exact dict rows, judged
  deduped ids, explicit must be a visible Space.
- Status/estop tampered active/registered/enabled="false"
  and container combo/reason/report rode to the frontend.
  Now only true True, judged text, shell dict rebuilt.
  Observe/action gate reason/as_dict and AutomationError
  reason/message judged; backend garbage is honest 503;
  audit log keeps only the exception type.
- Deferred created approval_id/run_id garbage rode; now
  judged identities or honest 503, dangerous/risk judged.
- Approved execute: future decided_at, foreign/tampered
  space, overlong command, non-dict approval, container
  status echo and unbounded approval_id echo all executed
  or rode. Now exact dict/status/binding, decided_at finite
  within window and not future, command exact <=2000,
  space re-validated against Owner visible Spaces before
  consume, consumed only true True, ids judged/no echo.

Validation: guard red 6 -> green 6; narrow regression
automation a/b/c + terminal a/b + shell d/e 36 passed,
batch2 + dual gate 49 passed separately, groundwork
21 passed / 4 red same 4 red on stash baseline (sidecar
environment, --noconftest labelled); ruff F,E9 clean.

Residual: stored bad rows cleaned read-side, not rewritten
or deleted (Hughes-approved deletion still needs backup +
list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine/hotkey,
true account.
