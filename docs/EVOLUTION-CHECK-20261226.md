# EVOLUTION-CHECK 20261226

Scope: evolution residual faces — gateway bodies
(`src/gateway/evolution_api.py`), engine store/record/read faces
(`src/ai/evolution.py`). experiment-check (lifecycle shapes),
mlops/eval/replay/gate checks already covered, not redone.
Probe first.

## Defects (probe-verified)
1. Fake owner approval via coercion: pydantic turned
   `owner_approved=1` / `"true"` into real True before the
   engine's true-only judgement; inf/nan/bool/string metrics and
   inf/negative/huge/string rehearse timeouts and container argv
   items passed the bodies.
2. Container/int `store_path` crashed construction (int read as
   fd); duplicate stored ids overwrote the original row (later
   fake APPLIED replaced PROPOSED).
3. A raising/non-callable deploy-gate creator crashed deploy;
   garbage golden decision (`allowed="false"`) allowed deploy.
4. One tampered status crashed the whole list/deploy/rollback/
   reject read; API `exp.status.value` crashed on tampered str.
5. `_record` rode raw unbounded details into the ledger hash.

## Fix
New sole authority `src/common/evolution_value.py` (delegates
lifecycle to experiment_value, cleaning to mlops_value): strict
body metric/timeout/argv judgement, StrictBool/StrictStr bodies,
judged store path, duplicate-id first-wins, deploy-gate creator
and golden boundary fail-closed (only real True + known state
allows), tampered status reads `unknown` and transitions refuse,
record details cleaned/bounded/masked before chain hash.

## Verification
Guard `tests/test_evolution_check_20261226.py` red 6 -> green
(see journal). Regression evolution+evolution_center+experiment
`--noconftest` labelled, CI terminal authoritative.

Residual: stored bad rows judged/skipped on read, not rewritten
(deletion needs Hughes approval). Unverified: CI terminal, full
conftest, resident old tree, real accounts (Hughes connects
after installing), Windows real machine.
