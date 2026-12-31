# PROJECT-CHECK 20261227

Scope: project summary verdict backfill residual
(`gateway/projects._enrich_batch` / `_goal_summary_out`);
summary-check-c envelope/build/unwrap/client/sidecar
judged surfaces not redone. Probes temp-dir only, fake
judge, fake secret shapes.

True defects (probe-proven): tampered verdict refilled
raw -- order -1/duplicate/bool wrapped or duplicated a
project, out-of-range/short entries crashed;
artifact_indices -1 wrapped to the last file and
duplicates repeated it; task/goal/output counts rode
fake (999, negative, string); outputs_capped "false"
rode truthy-shaped; output goal -1 refilled another
goal's path, owner garbage fell through, duplicate
outputs repeated; container last_activity value rode
secret into the response, garbage kind read None;
non-mapping plan crashed.

Fix: judgement stays sole-authority in the TS core;
`src/common/summary_value.project_verdict_or_none`
only refuses verdict shapes the core never emits
before local refill -- exact keys/types, entries/goals
lining up with the local batch, order a true
permutation, indices exact in-range strictly
increasing, outputs increasing pairs inside the
goal's artifact_indices with a known owner choice,
counts exact with completed+failed <= task_count and
output_count bounded by judged indices, preview cap
consistency (20 / outputs_capped), last_activity
none or float (finite or inf/-inf/nan token). Garbage
raises ProjectSummaryContractError fail-closed,
nothing echoes.

Guards: tests/test_project_check_20261227.py red 5 ->
green 6. Narrow regression guard + summary a/b/c +
dual project summary 27 passed (`--noconftest`, high
load labelled, CI terminal authoritative); ruff F,E9
clean. Gateway projects surface/lifecycle regression
recorded in journal.

Residual: owner/connect verdict backfill (summary-c
residual) not this batch. Stock bad rows not
rewritten/deleted (Hughes approved deletion:
backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old
tree, true sidecar, Windows, true accounts.
