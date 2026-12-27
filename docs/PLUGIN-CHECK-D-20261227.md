# PLUGIN-CHECK-D 2026-12-27

Scope: plugin residual d — dual-engine plugin-list adapter
(envelope/build/unwrap/client/sidecar/judge) and gateway plugin
list verdict refill. Earlier plugin-check (kernel registry/manager),
plugin-check-b (external/gateway/base), plugin-check-c (sandbox
models/store/registry error), migration-check, sandbox-check and
tool-check-b (plugin_tool adapter) not redone. Probe first.

True defects (probe-proved) and fixes, sole authority
`src/common/plugin_value.py` (`judged_plugin_space/method/params`,
`plugin_error_parts` delegating `failure_value`;
`plugin_list_plan_or_none`):

1. Container space `str()` repr (secret included) into the IPC
   envelope, 100k space accepted. Now bounded single token,
   garbage envelope reads `global_legacy`, garbage build Space
   still refused by `require_space_id`.
2. Unhashable method TypeError, unknown method echoed, bare-string
   params ValueError, secret-named params rode into the request.
   Now all judged fail-closed, neutral errors, secret keys dropped,
   typed plugin_facts preserved.
3. Non-mapping response/error crashed unwrap, container error
   name/message repr echoed, refusal params secret rode. Now
   neutral judged parts, true TS refusal still typed with reason.
4. Transport/sidecar exception raw text (secret included) echoed,
   garbage envelope reached the sidecar, non-mapping outcome
   crashed. Now type name only, garbage zero-reach, malformed
   outcome fail-closed.
5. Gateway verdict refill unjudged: negative index wrapped to the
   last plugin, out-of-range/bool index crashed, lying counts
   rode to the frontend, non-dict plan crashed. Now only the TS
   core's real emitted shape crosses (true int indices in range,
   unique, total = visible count, hidden = remainder, active
   within total); garbage verdict is a neutral 503, never a
   fabricated list.

Verification: guards `tests/test_plugin_check_d_guards.py` red
(collection, missing authority) -> green 6 passed; regression
plugin a/b/c/d guards + dual plugin-list 21 passed
(`--noconftest`, AUDIT_DB_PATH to tmp, high load labelled,
terminal state by CI); ruff F,E9 clean.

Residual: stock bad rows cleaned/skipped on read, not rewritten
or deleted (Hughes approved deletion; backup + list + CI-green
round required, no data deleted here). Unverified: CI terminal,
full conftest, resident old tree, real sidecar judgement beyond
the dual test, Windows real machine, real accounts.
