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

## 续批 b (trace-check-b)

Scope: dual-engine chain-of-thought contract residual shapes
(envelope/build/unwrap/transport/sidecar/judge, incl. trace_plan);
first-batch react/chain/traceability faces not redone, probe first.

True defects fixed (judgement extended in sole authority
src/common/trace_value.py, delegating to failure_value):
1. Container space_id stringified repr (secrets included) into the
   IPC envelope, astronomical length accepted. Now bounded token
   only, garbage reads global_legacy.
2. Unhashable method crashed build, bare-string params crashed,
   secret-named params rode into the request. Now judged
   fail-closed, secret keys dropped.
3. Non-mapping response crashed unwrap; container error
   name/message repr rode into the raised error; refusal params
   secret keys rode. Now neutral judged parts.
4. Transport/sidecar exceptions echoed raw text (secrets
   included), non-callable transport echoed, non-mapping sidecar
   outcome crashed, container space/method/params rode into the
   sidecar call. Now type name only, malformed fail-closed,
   garbage envelope never reaches sidecar.

Verification: guards red 5 -> green 5, + first batch 10 passed
(tests/test_trace_check_b_20261227.py, --noconftest under load,
final state per CI); ruff F,E9 clean. Dual-engine reasoning
regression 6 failed/1 passed in this sparse worktree because
sidecar/src/server.ts is absent (pre-existing environment,
not this batch).

Residual: stock bad rows cleaned on read, not rewritten/deleted
(Hughes approved deletion; backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
true sidecar judgement, Windows real machine.

## 续批 c (trace-check-c 2026-12-28)

Scope: tracing/trace residual new shapes; first batch
(react/chain/traceability), b (contract envelope/transport),
tracing-check (span/OTLP base shapes), span-check and
history-check-b faces not redone, probe first (temp dir only).

True defects fixed (judgement stays in sole authorities
src/common/tracing_value.py + src/common/trace_value.py,
delegating reserved/namespace identity to principal_names,
Windows stems to path_value, secret/split-secret to
session/grant authorities; no second copy):
1. Trace/correlation id: reserved placeholders (null/none/
   global_legacy), Windows aliases (CON/con.txt), namespace-dot
   spellings (agent.alice), trailing/double dots and
   secret-shaped tokens rode beside the bare id; id lists kept
   case-shadow duplicates (alice/ALICE/alice).
2. Span attributes: glued/camel sensitive keys (apikey/
   accessToken/clientSecret/csrf/jwt) rode unredacted,
   split-secret values rode, Token/token/TOKEN shadow keys
   coexisted, -0.0/giant-int/PUA/leading-mark/bidi values rode.
3. Name/scrub/error/redact: PUA and split-secret span names
   rode, fullwidth name was a second spelling; scrub_url kept
   secret path segments, fullwidth sensitive query keys and
   split-secret query values; error_text echoed secret/
   split-secret and crashed on evil __str__; redact_for_repr
   kept split-secret list values and shadow-duplicate keys.
4. OTLP endpoint: percent-encoded host/path, fullwidth host,
   non-canonical IPv4 (127.1/999.1.1.1/010.0.0.1) and
   leading-zero ports rode as a second endpoint spelling.
5. Evil subclass hooks (str/dict/list/int) crashed pure
   judgement; giant ints crashed ratio/epoch/duration with
   OverflowError; far-future epochs read fresh; -0.0 rode.

Verification: guards red 5 -> green 5 passed
(tests/test_trace_check_c_20261228.py); narrow regression
trace a/b/c + tracing + span + history-b 30 passed,
observability-check + observability-logs 19 passed after
sparse config/ added (1 initial red was sparse-missing
config/logging.yaml baseline, rerun green); --noconftest
under load, final state per CI; ruff F,E9 clean; premerge
script absent in sparse tree, not run, stated honestly;
tests zero deletions.

Deployment note: reserved/alias/namespace/secret trace ids,
glued sensitive attribute keys and shadow endpoint spellings
are refused/redacted from now on; stock rows read cleaned.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion; backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, true exporter/account.
