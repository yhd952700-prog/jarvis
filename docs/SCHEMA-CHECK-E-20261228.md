# SCHEMA-CHECK-E 20261228

Residual schema shapes after schema-check a/b/c/d and openapi-check
a/b. Sole authority `src/common/schema_value.py` (identity decoding
delegates to protocol, filler set delegates to principal_names).

Probe-proven defects, all refused now:
- `$ref`/`$dynamicRef` external/garbage (`file:`, `javascript:`,
  `http://evil`, `../`, empty, encoded traversal) rode into the
  validator library which resolves/fetches at validation time.
  Local `#`, `#anchor`, `#/$defs/name` keep.
- `$anchor` garbage and duplicate anchors; `$id`/`$schema`
  garbage or credential URLs; `format`/`contentEncoding`/
  `contentMediaType` garbage tokens; injection-separator unknown
  keywords (`type;evil`, `foo bar`). Vendor `x-custom` keeps.
- Shadow duplicate identities in properties/$defs/dependentRequired
  (`a` beside `&#97;`/`%61`/`=61`), filler-glyph property/required
  names. Case-distinct, spaced and accented names keep.
- Contradictory exclusive bounds (`exclusiveMinimum >= maximum`
  etc.), subnormal `multipleOf`, wholly unsatisfiable type+enum/
  const (JSON schema and pipeline fields).
- `discriminator`/`externalDocs`/`xml` garbage values (walked as
  plain data before): non-string propertyName, javascript: docs
  URL, `"false"` wrapped flag.
- Catastrophic nested-quantifier patterns (`(a+)+$`) in `pattern`,
  `patternProperties` and `pattern_or_none` hang the validator on
  near-miss strings. Bounded groups/alternation keep.

Guards `tests/test_schema_check_e_20261228.py` red 5 -> green 5.
Narrow regression schema/validator/openapi/argument 59 passed,
1 skipped (`--noconftest`, high load; CI is terminal proof).
359 contract method schemas and the skill-manifest schema still
judge clean. Ruff F,E9 clean. Premerge script not in sparse tree,
not run (honest). Tests zero deletions.

Deployment: external-$ref schemas, shadow-duplicate property
names, contradictory bounds and nested-quantifier patterns now
refuse at schema judgement; stored bad rows are read-refused only,
not rewritten/deleted (Hughes-approved deletion needs backup +
list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real model/MCP/OpenAPI accounts.
