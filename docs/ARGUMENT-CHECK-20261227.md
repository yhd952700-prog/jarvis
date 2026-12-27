# ARGUMENT-CHECK 2026-12-27

Scope: tool-call argument residual surfaces — provider delta
accumulation (`_accumulate_tool_call_delta`), history/tools wire
builders (`_messages_wire`/`_tools_wire`), schema-guided arg
coercion exact shapes (`arg_coercion.py`), nested schema judgement
(`schema_value.json_schema_or_none`). argv/cli/shell, stream
host_model_stream, MCP/RPC arguments and schema-check surfaces not
redone. Probes (temp dir only) proved each defect first. Sole
authority `src/common/argument_value.py`, delegating
stream/log/schema judgement, no copy.

True defects fixed:

1. Delta accumulator: non-dict `function` crashed the stream;
   container id/name/arguments were `str()`-ified (secret fields
   included) into the slot; evil str/dict subclass hooks crashed
   and threw their secret; slots and accumulated name/arguments
   were unbounded (5000 slots, 2M-char arguments proved). Now
   plain dict entries/function only, index normalized and capped
   at 64 slots, id judged, name/arguments exact bounded text
   fragments with capped accumulation, garbage reads empty.
2. History wire: container id/name stringified with secret,
   secret-named argument keys rode back to the provider,
   unserializable arguments crashed `json.dumps`, bare-string
   `tool_calls` char-split, 5000 calls / 2M-char arguments rode,
   evil dict messages rode verbatim. Now plain rows, calls capped
   64, id/name judged, arguments exact bounded text or judged
   dict (secret keys drop) dumped, garbage neutral `{}`, evil
   dict messages plain-copied via unbound access, non-dict rows
   drop.
3. Tools wire: container name/description stringified with
   secret, parameters rode unjudged (secret top-level key, nested
   evil dict crashing judgement), 5000 tools rode. Now plain
   rows capped 256, name id-judged (garbage tool drops),
   description bounded, parameters judged schema deep copy with
   secret-named top-level keys dropped (a declared `api_key`
   property nested under `properties` stays).
4. Arg coercion: evil str value hooks crashed and threw secret,
   evil schema dict `get` hook crashed, container argument keys
   rode to the executor, deepcopy failure aliased the caller's
   input, a 5000-deep JSON string repaired into a structure later
   dumps/validation would recursion-crash on. Now exact shapes
   only (dict/list/str), evil args dict plain-copied unbound,
   non-text keys drop, deepcopy failure fails closed with no
   args, JSON-string repair depth-capped at 64. Legit repairs
   unchanged.
5. Schema judgement: nested evil dict/list subclass hooks crashed
   `json_schema_or_none` and threw secret. Now unbound
   base-class access, exact scalar types only.

Guards: `tests/test_argument_check_20261227.py` red 6 -> green 6.
Narrow regression guards + model-hub tool-calls + schema guards
20 passed, hermes arg-coercion 2 passed, sort-sweep tool-call
1 passed (`--noconftest` high-load label, CI terminal decides).
Ruff F,E9 clean.

Residual: stock bad rows read-judged, not rewritten/deleted
(Hughes approved deletion; needs backup + list + CI-green round,
no data deleted here). Unverified: CI terminal, full conftest,
resident old tree, real provider stream/account, Windows real
machine.
