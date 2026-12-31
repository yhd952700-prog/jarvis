# AGGREGATION-CHECK 2026-12-27

Scope: `src/pipelines/aggregation.py` bodies (sum/avg/count/
minmax/groupby/percentile/moving/windowed). Transforms
(transform-check), pipeline base/builder and the dual-engine
aggregate contracts not redone. Probe first, defects proven
before fixing.

## True defects fixed (sole authority `src/common/aggregation_value.py`)

Field/record/number/key judgement delegates to `transform_value`;
no second copy.

1. Bare-string/dict data and non-dict rows crashed on `.get`;
   a bare string counted its characters. Now garbage data is a
   neutral `PipelineError`, non-dict rows are dropped, never
   counted.
2. `bool` counted as a number; NaN/inf poisoned sum/avg/min/max/
   moving averages; empty group-by min/max/median read NaN. Now
   only finite judged numbers cross (numeric text still counts),
   empty builtins read `None`.
3. Container/empty field, group-by and output-field names crashed
   or rode. Now judged at construction, neutral errors.
4. Container/tuple group keys rode into output records (secret
   included); unhashable keys silently dropped rows. Now scalar
   keys only, garbage-key rows skipped.
5. Garbage group-by aggregation specs crashed unpacking; unknown
   aggregation/window names echoed raw secret text; aggregation
   exceptions echoed raw text into warnings; callable group keys
   crashed the run. Now specs judged at construction, errors and
   warnings carry no raw input (type names only), failing key
   functions skip their row.
6. Percentiles bare-string/bool/out-of-range/container rode to
   the sidecar; moving/windowed bool/zero/text window sizes,
   zero slide and garbage `min_periods` rode or divided by zero.
   Now judged at construction (percentiles 0-100 deduped,
   positive bounded ints), integer percentiles keep `p50` keys.

## Verification

- Guard `tests/test_aggregation_check_20261227.py`: red 6 -> green 6.
- Regression guard + transform-check guard + `test_pipelines.py`
  + `test_pipelines_deep.py`: 241 passed (`--noconftest`,
  high-load labelled; terminal state is CI).
- ruff F,E9 clean.

## Residual / unverified

Stock bad rows not rewritten/deleted (Hughes approved deletion
needs backup + list + CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
