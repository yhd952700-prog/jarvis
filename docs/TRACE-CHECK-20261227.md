# TRACE-CHECK 2026-12-27

Scope: residual trace faces not already judged (span/OTLP =
tracing_value, audit trail = trail-check): ReAct and
chain-of-thought trace rendering + to_dict, capability
traceability readback. (5xx internal_error_body trace id was
judged by show-check/show_value in parallel; kept that sole
authority, no duplicate.)

True defects fixed (new sole authority src/common/trace_value.py,
delegating trace-id shape to tracing_value and nested metadata
cleaning to log_value.judged_jsonable):
1. Container step content/action_name/observation/action_input/
   metadata (secrets included) rode repr into ReAct trace text
   and to_dict; NaN timestamp emitted as-is.
2. ReActResult success="false" / total_steps="3" / inf duration
   rode into the result dict; non-step rows crashed to_dict/trace.
3. Chain step premises bare string split per character, container
   content/justification/metadata rode, NaN confidence / inf
   created_at emitted, string step_type crashed to_dict,
   container premises/metadata crashed.
4. Tampered capability traceability_chain bare string split per
   character / container items rode to callers (get_traceability
   + check_scope readbacks).

Verification: guards red 5 -> green 5 passed
(tests/test_trace_check_20261227.py, --noconftest under load,
final state per CI); ruff F,E9 clean. No pre-existing
react/chain/display/traceability tests in tree.

Residual: stock bad rows cleaned on read, not rewritten
(deletion needs Hughes approval). Unverified: CI terminal,
full conftest, resident old tree, Windows real machine.
