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
