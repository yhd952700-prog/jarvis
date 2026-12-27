# TOOLCALL-CHECK 2026-12-27

Scope: tool-call ingress residual surfaces — `parse_tool_call`
(model text -> call, kernel_tools) and the host `tool.execute`
handler (host_tool_execute). argument-check delta/wire/coercion,
tool-check registry/base and tool-check-b dual adapters not redone.
Probes (temp dir only, fake registry) proved each defect first.
Sole authority extended: `src/common/argument_value.py`
(name/strict-object/args/result-text judgement, delegating
stream/log judgement, no copy).

True defects fixed:

1. `parse_tool_call` crashed on None/container/evil-str model
   output (secret thrown by hooks). Now exact bounded text only,
   garbage reads None.
2. Duplicate JSON keys let the later tool win (`safe` then
   `danger`), duplicate args keys and NaN/Infinity rode into
   args. Now strict parse rejects duplicates/non-finite, and a
   lenient-parseable-but-strict-rejected call never falls through
   to the fuzzy path.
3. Non-object args (`[..]`/`false`/`"run"`) silently read `{}`
   and executed with empty args. Now args present-but-garbage is
   not a tool call; absent args still reads `{}`.
4. Tool name newline/huge/empty accepted; args/text unbounded
   (500k-char arg, 5000-deep nesting, 1.2M-char fuzzy text).
   Now bounded single-token name, args depth/nodes/total-text
   judged strictly (no silent truncation/drop/stringify).
5. Fuzzy fallback executed a tool merely mentioned in prose
   (`I will not call {"tool":"danger"...}`). Now fuzzy only for
   whole-output near-JSON (starts with `{`, optional fence);
   args present but unparseable never executes empty.
6. Host handler: `enabled="false"`/`1` bool()-read as on;
   non-mapping req/payload crashed; container employee_id was
   str()-ified (secret included) into the principal; evil-str
   tool, newline tool, evil-dict/NaN/huge args, unbounded/newline
   tool_call_id all rode. Now only true True enables, plain
   mapping req/payload, judged tool/args/employee/call ids,
   garbage refuses neutrally with zero execution. Execution args
   keep secret-named keys (a tool parameter may legitimately be
   a credential; vault_ref remains the sanctioned path).
7. Host result: secret-named output fields and container error
   repr rode to the sidecar, unbounded error_code rode. Now
   result text scrubbed of secret-named keys, container error
   reads empty, error_code judged id or None.

Guards: `tests/test_toolcall_check_20261227.py` red 8 -> green 8.
Narrow regression guards + openclaw tool-execute + argument-check
20 passed, jarvis-tools parse 3 passed (`--noconftest` high-load
label, CI terminal decides). Ruff F,E9 clean.

Residual: stock bad rows read-judged, not rewritten/deleted
(Hughes approved deletion; needs backup + list + CI-green round,
no data deleted here). Unverified: CI terminal, full conftest,
resident old tree, real sidecar/model, Windows real machine.
