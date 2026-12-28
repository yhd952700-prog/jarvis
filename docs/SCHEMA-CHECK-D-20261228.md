# SCHEMA-CHECK-D 20261228

Residual shadow/garbage/encoded shapes in the sole authority
`src/common/schema_value.py`; schema-check a/b/c judged surfaces
(pipeline validators, hermes arg_coercion, dual-engine protocol,
OpenAPI client generation, evil/secret/bounds) not redone. Probe
first (temp dir only), all proved before the fix. 24-house mockery
stays on per Hughes order until it flips to awe at how hard Jarvis
is pushed; this batch repays shadow constraints silently dropped,
split secret riding schemas, and encoded OpenAPI traversal.

## True defects fixed
1. Shadow keyword keys silently dropped constraints: fullwidth
   `ｔｙｐｅ`, `Type`, `type `, `additionalproperties`,
   `max_length`, `typ&#101;`, `%74ype`, homoglyph spellings were
   copied verbatim and the validator library ignored them, so
   protocol `validate` passed anything. Now schema-position keys
   that fold (decoded + squashed, delegating catalog
   `shadow_known_key`) to a known keyword refuse. Property names
   and const/default data keys are not keywords and keep; unknown
   vendor keywords keep.
2. Garbage keyword values failed open: `properties: []`,
   `additionalProperties: "false"`, `allOf: []`,
   `exclusiveMinimum: true` beside `minimum`, `type: ["string",
   123]`, `enum: "abc"` char membership, `required: "a"` char
   iteration, bool/string numeric bounds, uncompilable pattern
   and patternProperties keys, `"false"` bool flags. Now
   schema-position values judge by keyword kind (subschema /
   schema list / schema map / type names / string list / finite
   number / count / pattern / text / exact bool); bool
   subschemas and sane shapes keep. All 359 contract method
   schemas still judge clean.
3. Split/encoded secret rode schemas: `s,k-...`, `&#115;k-...`,
   `%73k-...` entered json const/title, pipeline enum, pattern
   and OpenAPI operationId past the plain session scan (const/
   enum also echoes in validation errors). `_unsafe_text` now
   delegates split/encoded judgement to the distill authority,
   long prose in overlapping windows; `100% coverage` and
   `fish & chips` keep.
4. OpenAPI encoded traversal and shadow duplicates:
   `/%2e%2e/admin`, `%2f`/`%5c` segment smuggling and invalid
   URI chars (backtick/pipe/caret) rode the literal dot-segment
   check; percent/fullwidth/equivalent-template routes beside
   the exact route under the same method, shadow operationIds
   (`getUser` beside `get-user`) and padded operationIds were
   second identities in the generated client. Now refused;
   equivalent template under a different method, unicode and
   encoded-space paths keep (real spec: 972 paths / 1136
   operationIds, no squashed duplicates).
5. `-0.0` rode judged copies (finite/range/enum/json minimum
   and const); now canonical `0.0`.

## Verification
Guard `tests/test_schema_check_d_20261228.py` red 5 -> green 5;
narrow regression schema a/b/c/d 20 passed, validator +
openapi + argument 22 passed / 1 skipped, backend-suggest +
protocol guards 11 passed (`--noconftest` under load; CI
terminal is the proof). Stored bad rows are read-refused only,
never rewritten or deleted (Hughes-approved deletion needs
backup + list + CI-green round). Deployment note: shadow
keyword spellings and garbage keyword values now refuse the
whole schema (tool parameters fall back to the empty-object
default), split/encoded secret text refuses, encoded
traversal/shadow OpenAPI routes refuse. Unverified: CI
terminal, full conftest, resident old tree, Windows real
machine, real model/MCP/OpenAPI accounts.
