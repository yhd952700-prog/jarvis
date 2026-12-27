# EXECUTOR-CHECK 2026-12-26

Scope: kernel ActionExecutor / Action / ActionResult shape judgement
(`src/kernels/execution/__init__.py`). Tool-framework executor
(tool-check) and host-command local_executor (shell-check) were not
redone; probes first proved each defect below. Sole authority:
`src/common/executor_value.py` (delegates label/bool judgement to
`catalog_value`/`policy_value`).

## True defects fixed
1. Executor returning `{"success": "false"}` / `"0"` / a list was
   bool()-read as a successful action. Now only true `True` succeeds,
   only true `False` is an explicit failure, anything else is
   unconfirmed and fails closed; container error/code shapes no
   longer repr-ride into the result.
2. Garbage scope (`"banana"`, a list) raised ValueError out of
   `execute()` instead of an honest failed result; non-mapping
   inputs were handed to the capability anyway; container
   id/capability/agent shapes rode in; `agent_claimed="false"` was
   truthy and flagged attribution. Now the whole Action shape is
   judged at entry and garbage refuses with zero capability calls.
3. Timeout garbage: `"x"` crashed into a generic failure, `True`
   read as 1 second, `1.9` truncated, huge values waited forever.
   Now absent/0 keeps the 300s default, a true int in [1, 86400]
   passes, garbage refuses before execution.
4. Inputs were a live alias: an executor mutating nested inputs
   rewrote the caller's action. Inputs are now deep-copied at the
   gate (content size uncapped; file-write payloads are large).
5. `ActionResult` direct construction trusted shapes
   (`success="false"` stored verbatim); `make_action_id` repr-rode
   container goal/task and string/bool/negative attempts into the
   idempotency key; capability reentrant/hard-side-effect list
   membership crashed on container ids. All judged now; a resolver
   returning a non-callable reads unresolvable, never "agent exists".

## Verification
Guards `tests/test_executor_check_guards.py` red 5 -> green 6;
regression executor guards + `tests/kernels/execution/` +
execution tool bridge 170 passed, 2 xfailed (`--noconftest` under
host load, CI terminal is the proof). Residual: stored bad rows are
not rewritten (deletion needs Hughes approval); Task/Goal/Plan
dataclass shapes beyond the Action boundary were not redone here.
