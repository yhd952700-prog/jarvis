# Experiment-check-b 20261227

Scope: experiment residual exact/secret/unbounded shapes.
Experiment-check first batch (evolution lifecycle) and
evolution-check a/b judged surfaces not redone; probe first,
temp-dir only, all defects proven before fixing. Judgement stays
with the sole authorities `src/common/experiment_value.py` and
`src/common/mlops_value.py`; secret shape delegates to redaction.

## True defects fixed

1. Huge ints crashed: `observed_or_none(10**400)` /
   `finite_or_none(10**400)` raised OverflowError, so
   propose/benchmark/metric logging crashed instead of failing
   closed. Now non-finite neutral / ValueError at the gate.
2. Evil subclasses faked values: evil float read as 999.0 metric,
   evil-eq string impersonated a run status, evil list/dict hooks
   manufactured tags/metrics, evil int passed step/count/shape.
   All mlops_value judgements are exact-type now.
3. Secret/bidi text rode: whole and embedded secret-shaped
   identity/text/tags/params values, secret artifact paths, and
   camelCase credential keys (`privateKey`/`apiKey`) were stored
   and echoed (compare/reproduction/training result). Now refused
   or stripped at the authority; tampered rows are judged on read.
4. Shared-DAG hang: a 50-wide shared-dict DAG hung
   `bounded_clean`/`clean_value` traversal (>30s probe timeout).
   Both carry node budgets (history shares one budget); huge ints
   and over-long text never ride the ledger.
5. Unbounded tracker state: artifacts/metrics keys/metric logs
   grew without bound; deep child hierarchy RecursionErrored.
   Caps: artifacts 1000, metric names 1000, logs 10000/name
   (latest kept), hierarchy iterative with a 1000-node budget.
6. Path faces: evil PathLike / secret / symlinked `tracking_dir`
   accepted; artifact size followed symlinks. Now judged path,
   symlink refused, size only from `lstat` regular files.
7. Evil experiment subclass property rode secret identity into
   training/evaluator results; exact type required and result
   fields re-judged.

## Verification

- Guard `tests/test_experiment_check_b_20261227.py`: red first
  (2 failed + DAG timeout), green 4 passed.
- Narrow regression (`--noconftest`, high load labelled, CI
  terminal is authority): guard + experiment first +
  evolution-check-b + mlops-check 24 passed; evolution +
  vclose + phase4 mlops 35 passed; model-mlops
  tracker/artifact/experiment/registry selection 24 passed.
- ruff F,E9 clean; premerge checked before merge; tests zero
  deletions.

## Residual / unverified

Stored bad rows are read-cleaned/skipped, not rewritten or
deleted (Hughes deletion batch needs backup + list + CI-green
round; this line deleted no data). Unverified: CI terminal,
full conftest suite, resident old tree, Windows real machine,
real accounts/upstreams.
