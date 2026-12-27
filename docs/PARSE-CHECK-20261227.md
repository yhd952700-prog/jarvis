# PARSE-CHECK 20261227

Scope: dual-engine llm-json adapter envelope/build/unwrap/client/
sidecar/judge + caller verdict backfill (`src/common/llm_json.py`)
+ strict `parse_json_object`. Tool-call parsing (toolcall-check),
argument shapes (argument-check), TS judgement core not redone.
Probes temp-only, fake judge/transport first proved all.

Judgement sole authority `src/common/parse_value.py`, envelope/
params/error delegate `failure_value`, TS core unchanged.

## True defects fixed
1. Container space repr (secret) into IPC, 100k space accepted.
   Bounded single token, garbage reads `global_legacy`; explicit
   garbage build Space refused.
2. Unhashable method crash, unknown method echoed, bare-string
   params crash, secret params riding. All judged fail-closed,
   secret keys dropped.
3. Non-mapping response/error crash unwrap, container error repr
   echo, refusal params secret. Neutral judged parts, message
   fixed per known reason, params cleaned.
4. Transport/sidecar exception raw echo, garbage sidecar outcome
   accepted, missing outcome KeyError. Only exception type name,
   outcome verdict-judged before envelope.
5. Caller verdict backfill unjudged: garbage action fallthrough
   (AssertionError on empty input), raise source KeyError/secret,
   container message repr into ValueError, non-mapping verdict
   crash, repair accept with no opener/scalar returning None,
   garbage opener/index, extra secret keys. Only exact TS verdict
   consistent with staged facts; garbage neutral contract refusal.
6. Evil str subclass hooks throwing secret; repair result NaN/
   inf/200k nodes/deep nesting accepted. Exact text copy first
   (hooks never run), result bounded finite exact-container shape
   as the acceptance fact.
7. `parse_json_object`: duplicate keys last-wins, `1e999` inf,
   unbounded nodes/depth, evil strip hook. Exact text, duplicate
   keys refused, result shape judged.

## Verification
Guard red 6 -> green 6 passed. Narrow regression guard +
validator-check + dual llm-json + llm-json-repair 14 passed /
4 red, same 4 red on stash baseline (venv missing `json_repair`,
`--noconftest` high-load labelled, CI terminal authoritative).
True TS resident legal walk (array-first, fence, empty/too-long/
not-json messages) passed with an injected repair stub.
Ruff F,E9 clean; premerge recorded in journal.

Residual: stock bad rows read-cleaned/skipped, not rewritten or
deleted (Hughes approved deletion; backup+list+CI-green round,
this line deleted no data). Unverified: CI terminal, full
conftest, resident old tree, real json-repair in this venv,
Windows real machine, real model/account.
