# SCHEMA-CHECK 2026-12-26

Scope: pipeline schema/validators (`src/pipelines/validation.py`:
SchemaValidator + Required/Type/Range/Regex/Unique siblings, report,
process) and schema-guided argument repair
(`src/integrations/hermes/arg_coercion.py`). Tool-input schema
judgement (tool-check) was not redone; probes first proved each
defect below. Sole authority: `src/common/schema_value.py`
(delegates label/flag judgement to `catalog_value`/`policy_value`).

## True defects fixed
1. Schema fail-open: unknown type passed anything, `True` passed
   int/number, NaN passed min/max, bare-string enum substring-matched
   ("min" in "admin"), enum `1` matched `True`, bad pattern only
   warned and records passed. Now garbage schemas are refused at
   construction; bool is never int/number; NaN/Inf/huge is an error;
   enum membership is strict-type.
2. Schema shape crashes: non-dict schema/fields/rules, list type,
   non-string pattern, string min/min_length all crashed at record
   time; min>max / min_length>max_length / negative lengths / empty
   enum / unknown rule keys silently rode. Now judged at
   construction (ValueError), caller dict is copied (live-alias
   mutation no longer rewrites enforced rules), non-dict record is
   an error not a crash.
3. Sibling flags: `fail_on_error`/`allow_empty_string`/`allow_null`/
   inclusive `"false"` bool()-read as on. Now only true booleans.
   Bare-string required_fields split into characters; now one field.
   TypeValidator garbage type crashed isinstance; bool passed int.
   RangeValidator float()-coerced "5"/True, NaN value/bound passed,
   huge int crashed OverflowError. RegexValidator garbage/invalid
   pattern crashed at validate time. UniqueValidator crashed on
   unhashable values, counted two missing fields as duplicates, and
   1 == True. All judged; unique keys are strict-type and
   container-safe, missing is not a duplicate.
4. Process/report: dict data iterated keys and crashed; merge of
   garbage crashed and merged issues aliased the source lists. Now
   records must be a list, merge copies and refuses non-reports.
5. Arg coercion: cyclic anyOf schema RecursionError-crashed the
   dispatch path; `"1_000"` repaired to 1000.0 via float() underscore
   rules; `"[NaN]"` repaired into a NaN float; nested undeclared
   values aliased the caller's input despite the no-mutation
   contract. Now cycle/depth-guarded (no reinterpretation),
   underscore numbers and non-JSON constants are kept as strings for
   schema validation to reject, and the result is a deep copy.

## Residuals
- Stored bad rows are read-judged, not rewritten (deleting data
  needs Hughes approval).
- SchemaValidator still ignores undeclared record fields (no
  additionalProperties concept in this schema dialect); adding one
  is a product decision, not done here.

## Residual batch b (2026-12-26 evening)

Scope: dual-engine IPC contract validation
(`src/dual_engine/protocol.py` validate/method_schema/signing) and
OpenAPI client generation (`src/common/backend_suggest_a.py`);
pipeline/arg-coercion surfaces from the first batch not redone.
Judgement extended in the same sole authority
`src/common/schema_value.py` (`json_schema_or_none`,
`openapi_paths_or_none`); keyword semantics stay with jsonschema.

True defects fixed (probe-proved):
1. Garbage schema crashed/leaked: str/list/None schema
   AttributeError, bad pattern re.error, bad/remote `$ref`
   referencing error, garbage keyword shapes TypeError/
   AttributeError, bool `True` schema passed anything, cyclic
   schema passed, NaN `maximum` bound passed everything. Now
   judged deep copy (dict only, string keys, finite floats,
   cycle/depth/node caps) and every library failure is
   `CONTRACT_INVALID: invalid schema`, no exception leak.
2. NaN/Inf values passed `type: number` (NaN passes every bound).
   The number type checker now requires finite; integer pin kept.
3. Error text echoed payload: additionalProperties named payload
   keys (a token-shaped key rode into logs), container `path`
   repr rode, overlong location field names rode. Now generic
   unknown-fields reason, judged path, bounded location parts.
4. `method_schema` container method crashed unhashable, overlong
   method echoed whole, and the returned schema aliased the
   global contract (caller mutation rewrote it for later
   requests). Now garbage is METHOD_UNKNOWN without echo and the
   schema is a deep copy. Empty/container signing token crashed
   AttributeError or signed with an empty key; now
   AUTH_TOKEN_MISSING, verify reads False.
5. `generate_ts_client` garbage spec crashed ValueError/
   AttributeError, jsonschema ValidationError echoed the
   instance, int path keys and container operationIds str()-ified
   into the generated client. Now judged paths shape, fixed
   ValueError messages, no instance echo.

Guards: tests/test_schema_check_guards.py +3 (red 3 -> green 3);
regression schema guards + backend_suggest_a + protocol
jsonschema equivalence 22 passed + 1 sparse-tree env red
(sidecar entry absent, parent stash same red), --noconftest
high load, CI terminal proof.
