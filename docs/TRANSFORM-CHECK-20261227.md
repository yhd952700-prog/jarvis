# TRANSFORM-CHECK 2026-12-27

Scope: `src/pipelines/transforms.py` residual bodies (filter/map/
reduce/sort/dedup/rename/typecast/normalize/split/join).
Pipeline base/builder (pipeline-check) and CSV shapes (csv-check)
not redone. Probe first, defects proven before fixing.

## True defects fixed (sole authority `src/common/transform_value.py`)

Text judgement delegates to `failure_value`; no second copy.

1. Bare-string/dict input iterated as records; non-dict rows and
   non-record mapper results rode through. Now input/output must
   be lists of records, garbage rows dropped with error count,
   mapper must return a record.
2. Predicate/mapper/aggregation exceptions echoed raw secret text
   into warnings; unknown operator / keep / join_type containers
   echoed in errors. Now warnings carry type names only and
   configuration errors are neutral.
3. Non-callable predicate/mapper/value_func/key_func, container
   field names, bare-string field lists (char-split), garbage
   mappings/aggregations/ranges/delimiters crashed mid-run or
   rode. Now judged at construction, fail-closed `ValueError`.
4. Unhashable group/dedup/join keys crashed (dedup `keep="last"`
   uncaught, error rows kept by `id()`). Now only scalar keys
   cross; garbage-key rows skipped with error count.
5. Fake flags: `reverse="false"` reversed, `keep_original="false"`
   kept, `strict="false"` raised. Only real `True` is on.
6. Fake casts: `bool("false")` was True, bool cast to int 1,
   NaN/inf cast/normalized through, container values `str()`-
   repr'd into fields. Now judged bool/int/finite-float/scalar
   text only; failed casts keep the original value.
7. Normalize bool/NaN values produced norms; split container
   source repr'd into target field. Now non-finite/non-number
   values get no norm, container source reads empty.

## Verification

- Guard `tests/test_transform_check_20261227.py`: red 10 -> green 10.
- Regression guard + `test_pipelines.py` + `test_pipelines_deep.py`
  + `test_pipeline_check_20261227.py`: 243 passed
  (`--noconftest`, high-load labelled; terminal state is CI).
- ruff F,E9 clean.

## Residual / unverified

Stock bad rows not rewritten/deleted (Hughes approved deletion
needs backup + list + CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
