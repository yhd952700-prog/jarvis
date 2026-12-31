# EXPERIMENT-CHECK 20261227

Scope: evolution experiment lifecycle residual
(`src/ai/evolution.py` propose/benchmark/approve/deploy/
monitor/rollback/reject/rehearse/deploy-gate/replay/list/
store load-save, gateway surface via engine authority).
mlops-check (tracker/feature/registry/lightweight experiment),
eval-check (experiment identity), replay-check (replay
folding), flag-sweep already covered, not redone. Probe first.

## Defects (probe-verified)
1. Fake improvement deploy: `benchmark(inf)` read improved,
   approved and deployed; baseline `-inf`/NaN/bool/string and
   container description/proposer/approver rode into ledger.
2. Fake approvals: `owner_approved="false"` counted as owner
   approval for HIGH tier; rehearsal `passed="false"` passed
   the medium/high sandbox gate in deploy (list read it false).
3. Crashes: container category crashed `tier_for_category`;
   unhashable experiment id crashed lookup with TypeError;
   stored garbage rows (container category/description/
   approver, string judgement/rehearsal, inf observed, NaN
   created_at, bare-string history) crashed list/is_improved/
   deploy; direct construction kept bare-string history and
   string status.
4. Deploy-gate creator container approval_id was str()-repr'd
   into a pending gate id; gate decision container repr rode
   into the error.

## Fix
New sole authority `src/common/experiment_value.py`
(delegates identity/text/metric/enum/cleaning to
mlops_value): finite metrics only, real text/identity,
garbage category reads '' -> HIGH tier, safety flags count
only real True, present-but-garbage judgement reads
inconclusive (no bare-scalar fallback), rehearsal/history/
gate-status/timestamp judged, stored rows judged on load
(bad baseline/status rows skipped, not rewritten).
Engine judges inputs before mutation, read faces judge
tampered attributes, lookup garbage reads KeyError.
Scalar benchmark clears a prior count judgement.

## Verification
Guard `tests/test_experiment_check_20261227.py` red 7 ->
green 7. Regression evolution+evolution_center+replay-check
30 passed, 1 failed pre-existing sparse-tree environment
(frontend/src/workbench/settings-island.tsx not in sparse
checkout), `--noconftest` labelled, CI terminal authoritative.

Residual: stored bad rows judged/skipped on read, not
rewritten (deletion needs Hughes approval); attribute
assignment after construction judged on read faces;
deterministic metrics contract unchanged. Unverified: CI
terminal, full conftest, resident old tree, real accounts
(Hughes connects after installing), Windows real machine.
