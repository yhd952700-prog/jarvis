# ACTION-CHECK 2026-12-26

Scope: automation action contracts (`src/automation/contracts.py`,
`src/automation/sessions.py` backend-result/capability faces) and
desktop-control action models (`src/ai/desktop_control/models.py`).
Kernel ActionExecutor (executor-check), tool executor (tool-check),
host shell (shell-check) and session identity/plan entry
(session-check-b) were not redone; probes first proved each defect
below. Sole authority: `src/common/action_value.py` (delegates to
`session_value`/`policy_value`).

## True defects fixed

1. Backend result `ok="false"` / `1` / `None` / a string was
   bool()-read in `AutomationSession.execute`: guard success was
   recorded and the audit outcome read "allow" for an unconfirmed
   action. Now only a real `ActionResult` with true `True`
   succeeds; garbage/exception results become an honest `failed`
   result, record failure, and audit "failed". Ticket consume
   likewise only true `True` passes.
2. Garbage capability from a backend (`reversibility="banana"`,
   container reason, raising `capability()`) crashed `describe()` /
   audit on `.value` or claimed reversible. Now anything that is
   not a judged `ActionCapability` reads irreversible
   (`capability_unavailable`), never pretend-rollback.
3. Direct contract construction trusted shapes: string target /
   reversibility crashed `fingerprint()` / `to_dict()`, list action
   and NaN/bytes params repr-rode into the confirmation
   fingerprint, params were a live alias mutable after
   confirmation, `ActionResult(ok="false", status="banana")` and
   garbage tickets stored verbatim. Now exact enum strings
   normalize, garbage refuses with ValueError, params/detail are
   judged JSON-native and deep-copied.
4. Observation read surface crashed or invented facts:
   `foreground="false"` rode as truthy text, `bounds="abcd"` read
   as four character bounds, unsupported windows claimed element
   counts, dict rows crashed `to_dict()`/`digest()`, summary was a
   live alias. Now read faces clean garbage to empty/unknown,
   flags only true `True`, unsupported count reads 0.
5. Desktop `ActionResult(ok="false", verified="false")` and audit
   entries stored truthy garbage; `make_record_event` accepted
   list-of-pairs params, crashed on unhashable kind, and aliased
   nested params into the recording. All judged now.

## Verification

Guards `tests/test_action_check_guards.py` red 6 -> green 6;
regression action guards + automation batch2/groundwork +
session-check-b + desktop-control 84 passed, 5 failed
(`--noconftest` under host load, CI terminal is the proof); the
failures are sidecar emergency-stop environment reds, reproduced
on the parent tree (stash) for
`test_emergency_stop_freezes_session`, and
`test_fake_backend_full_loop_and_audit_chain` passed on rerun.
Residual: stored bad rows are not rewritten (deletion needs Hughes
approval); backend detail/params keep the session JSON bounds.
