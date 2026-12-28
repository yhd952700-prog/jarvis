# OPENAPI-CHECK 20261227

Residual exact/secret/unbounded shapes in the OpenAPI contract
surface; schema-check a/b/c judged surfaces not redone. Probe first
(temp dir only), all proved before the fix. Judgement stays with the
sole authority `src/common/schema_value.py`.

## True defects fixed

1. Garbage version accepted: a bare `^3.` prefix passed `3.`,
   `3.evil`, a 100k-digit version and a secret-shaped newline tail.
   Now `openapi_version_or_none` only accepts exact bounded
   `3.<minor>[.<patch>]`; the weak second jsonschema judgement in
   `backend_suggest_a` is deleted.
2. Garbage path templates accepted and emitted verbatim into the
   generated TS client: no leading slash, scheme/authority, space,
   quote, backslash, dot segments, `//`, query, fragment, invalid
   percent escapes, unbalanced/duplicate template variables. Now
   refused in `openapi_paths_or_none`. The real `openapi.yaml`
   (972 paths / 1136 operations) still judges clean.
3. Operations silently dropped: `trace` and uppercase/unknown
   method keys, unresolved `$ref` path items and garbage
   `parameters`/`summary` read as a smaller valid contract;
   duplicate operationIds were renamed away. Now `trace` counts and
   the rest are refused.
4. Digit-leading operationId emitted an invalid TS identifier
   (`123abc:`); now prefixed `op`.
5. `contract_status` counted operations by substring of the
   generated client (a path containing the marker inflated the
   count), rode tampered cache counts/extra keys, crashed on
   garbage `spec_path`, and followed a symlinked spec. Now counts
   judged operations, cache hits are exact-judged, garbage paths
   read unavailable, symlinks refused.
6. `scripts/verify_openapi_contract.py` crashed on garbage shapes
   (entry int, paths list) and fake-passed others (spec list,
   garbage path key ignored, duplicate normalised paths hiding an
   extra operation); the committed contract was whole-read with
   duplicate YAML keys last-wins. Now compare is fail-closed
   ValueError, `trace` is a method, and the contract read is
   bounded strict YAML.

## Verification

Guard `tests/test_openapi_check_20261227.py` baseline 5 failed ->
5 passed. Narrow regression guards + schema-check c/guards +
backend-suggest-a + yaml-check, `--noconftest` under load (one
yaml-check red was the sparse tree missing root `error_types.py`,
baseline-identical, green after sparse add); CI terminal is the
proof. Ruff F,E9 clean. Stored bad rows are read-refused only,
never rewritten or deleted (Hughes-approved deletion needs
backup + list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
OpenAPI accounts.
