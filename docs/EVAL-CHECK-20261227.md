# EVAL-CHECK 2026-12-27

Scope: llm-eval dual-engine contract residual (envelope/build/
unwrap/client/sidecar/judge) + benchmark judgement client/sidecar
residual. evaluation-metrics (metric-check-c), evaluation-
aggregate (aggregate-check), eval ledger/aggregator/sizing/mlops
(eval-check 20261226), benchmark build/unwrap (benchmark-check)
already judged, not redone. TS cores untouched.

Probe-proven defects: container/huge space repr-rode envelope;
unhashable method crashed, unknown method echoed; bare-string
params crashed, secret params rode; non-mapping response/error
crashed unwrap, container error repr echoed; transport/sidecar
exceptions echoed raw text; garbage sidecar envelope and
non-mapping outcome crashed. Benchmark client/sidecar same
raw-echo/crash residual.

Fix: eval_value judged_eval_space/method/params + eval_error_parts
delegating failure_value (sole authority, no copy); llm-eval
contract and benchmark client/sidecar fail closed neutral,
secret params dropped, garbage envelope zero sidecar touch,
typed TS refusals still mapped with judged parts.

Guard tests/test_eval_check_20261227.py red 4 -> green 4
(--noconftest labelled). Regression eval/benchmark/aggregate
guards 12 passed; 10 red are sparse-tree missing modules
(src.cli etc.), pre-existing environment, CI terminal decides.
ruff F,E9 clean.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
true sidecar, Windows, real accounts.
