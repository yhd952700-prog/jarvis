# STREAM-CHECK 2026-12-27

Scope: dual_engine `host_model_stream` residual surfaces
(req/payload shape, employee/model identity, tools/tool_calls
bounds + secret params, provider stream shape, supports flag,
model echo, budget verdict). Prior dual-check/host slices and
TS core not redone; probe first.

True defects (probe-proved) and fixes — sole authority
`src/common/stream_value.py`, delegating `failure_value` /
`log_value.judged_jsonable` (secret-named keys drop):

1. Non-mapping req/payload crashed; evil dict subclass echoed
   its secret from a `get` hook. Now plain dict/list only,
   neutral `payload_invalid` refusal, hooks never run.
2. Container `employee_id` stringified (secret included) into
   the provider factory; unbounded/control-char `model_pk`
   rode through. Now bounded single-token ids, garbage never
   reaches the factory.
3. Tool parameters / provider tool_call arguments carried
   secret-named keys (incl. nested) to provider/sidecar; tool
   description unbounded; tool name control chars accepted.
   Now judged params, bounded description, id-judged name.
4. Message tool_calls uncapped (500 accepted); `tool_call_id`
   unbounded. Now capped at 64, id judged.
5. Bare-string/dict provider "stream" char/key-split into fake
   chunks; evil event dict hooks ran. Now real token iterable
   only, plain event dicts only, fail-closed.
6. `supports_tool_calls="false"` read as support; model name
   echoed unbounded with control chars. Now only literal
   `True` supports; model echo bounded single-line.
7. Budget evil verdict dict crashed with secret echo. Now
   plain mapping only, garbage reads `allowed: False`.

Guards: `tests/test_stream_check_20261227.py` red 7 -> green 7.
Regression host_model_stream + openclaw_model_c + guards
24 passed / 1 skipped (`--noconftest` labelled, CI terminal
decides). Stock bad rows not rewritten/deleted. Unverified:
CI terminal, full conftest, resident old tree, real provider
stream / sidecar, Windows real machine.
