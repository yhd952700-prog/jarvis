# KPI-CHECK-D 20261228

Scope: KPI residual consistency shapes — cancelled task
rows, submitted cap vs parts, success-rate cap distortion,
garbage agent_stats, shadow duplicate agent_types. KPI
first batch/b/c, report a-j and aggregate a-e judged
surfaces not redone; probe only in a temp directory, all
defects probe-proven. 24 opponents mockery stays on until
it flips to awe (Hughes order).

Sole authority: `src/common/report_value.py`
(`clean_kpi_report_row`, `clean_employee_stats_row`,
`report_rate`, `report_text_list`); the employee producer
delegates, no second copy.

True defects fixed:
1. Cancelled task rows vanished from every KPI bucket:
   the lifecycle vocab has no cancelled member, so stock
   cancelled rows read "" — submitted read below the task
   rows and the rate read 100. Cancelled counts failed
   (like cancelled goals); submitted covers every judged
   task row, garbage-status rows included.
2. Submitted cap read below its own parts: each part caps
   at 1e12 but submitted also capped at 1e12, so a row (and
   the pool sum beside it) showed submitted below
   completed+failed+pending+running. Submitted cap is now
   the parts bound (4e12 KPI row, 3e12 employee stats,
   2e12 goals).
3. Success rate distorted by the display cap: 1e13
   completed beside 1e12 failed read 50%. The ratio now
   uses raw exact counts, scaled so giant ints stay cheap.
4. Garbage `agent_stats` hid the claimed agent count
   (read 0 beside agent_count 5); only a real stats dict
   overrides the claimed count.
5. Shadow duplicate agent types triple-counted (Coder
   beside coder beside fullwidth CODER beside one agent);
   the text list folds shadow spellings, first wins.

Guards: `tests/test_kpi_check_d_20261228.py` red 5 ->
green 5. Narrow regression and ruff recorded in the
journal (`--noconftest`, high-load labelled; terminal by
CI). Tests zero deletion.

Residual: stock bad rows cleaned on read, not rewritten or
deleted (Hughes-approved deletion needs backup + list +
CI-green round; none deleted here). Deployment note:
cancelled tasks now count failed in KPI, submitted may
read up to the parts bound, rates are true ratios beside
capped counts. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real accounts.
