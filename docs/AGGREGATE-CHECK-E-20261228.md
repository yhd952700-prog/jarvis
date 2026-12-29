# Aggregate check e (2026-12-28)

Residual shapes; aggregate a-d, report/kpi/transform judged
faces not redone. Probe-proven first, temp dir only.
Judgement stays in `aggregate_value` / `aggregation_value`.

1. Cancelled tasks read absent from every bucket in
   `aggregate_result_rows` (status vocabulary had no
   cancelled member), so their errors vanished from
   `aggregate_results` while total/success-rate counted
   them. Cancelled now counts failed, matching
   kpi-check-d.
2. `judged_aggregate_groups` capped each group at 100k
   operands but not the total: 200 groups x 100k rode IPC
   unbounded. The operand cap is now the total.
3. Callable aggregation results carrying bidi/invisible
   text rode output records while group keys refused it;
   now refused the same.
4. Moving-average record copies kept numeric credential
   fields (`api_key=12345`); sensitive-named non-text
   values drop, count-like names (`token_count`) keep.
5. Output-field collisions silently overwrote result
   keys: sum/avg output `count` or the group field, count
   output = group field, group-by out-field `count`/group
   field, percentile/min-max group field `count`/`p50`/
   `{field}_min`, moving-average output = source field.
   Shadow spellings collide too
   (`aggregation_names_collide`, principal shadow fold).
   Construction and tampered-state rejudgement both
   refuse with PipelineError.

Guard `tests/test_aggregate_check_e_20261228.py` red 5 ->
green 5. Narrow regression aggregate a/b/c/d +
aggregation + kpi-d 34 passed, pipelines aggregate
subset 12 passed (`--noconftest`, high load; terminal
state is CI). Ruff F,E9 clean. Premerge script not in
sparse tree, not run. Tests zero deleted. Stock bad rows
not rewritten/deleted. Unverified: CI terminal state,
full conftest, resident old tree, Windows, real
accounts. Deployment: cancelled counts failed in
aggregate results; group operand total cap 100k;
colliding output/group field names now refuse at
construction.
