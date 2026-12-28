# KPI-CHECK-B 20261228

Scope: KPI residual consistency/identity shapes — cleaned
pool row, employee `generate_kpi_report`, goal accounting,
pool aggregate, roster/stats/agent KPI faces, stored KPI
counters. KPI first batch, report a-h and aggregate a-c
judged surfaces not redone; probe only in a temp directory,
all defects probe-proven. 24 opponents mockery stays on
until it flips to awe (Hughes order).

Sole authority: `src/common/report_value.py`
(`clean_kpi_report_row`, `clean_employee_stats_row`);
aggregate/employee/store/gateway faces delegate, no second
copy.

True defects fixed:
1. Submitted below terminal+pending+running and per-agent
   sums above totals rode the cleaned row; totals now
   reconcile upward with every judged row beside them
   (capped like counts). Producer likewise, and assigned
   work (counted nowhere) is pending work.
2. Shadow goal state never finished and shadow goal id was
   a second goal (double submitted/finished); garbage or
   evil-subclass state created/burned a submitted goal.
   Now canonical goal id, exact judged state, garbage
   state touches nothing.
3. Namespace pool name rode as generic text and a blank
   judged row name stayed blank beside its registry key;
   names judge as identity, blank falls back to the key
   (judged display names kept).
4. Roster stats / summarize / list-agents / get-agent
   echoed raw name, counters, latency and status
   (secret/container/negative/huge rode, tampered
   registries crashed `len()`/`.value`); all judge via
   report_value now.
5. Stored garbage KPI counters crashed deserialize via
   `int()`/`float()` (whole roster load) or counted
   True/negative/huge; counters judge on read and on
   serialize, bare-string goals is one goal.

Guards: `tests/test_kpi_check_b_20261228.py` red 7 ->
green 7. Two pinned expectations updated for the stronger
reconcile (submitted covers pending/running; garbage
counter reconciles up to the judged per-agent sum), no
assertion lowered, tests zero deletion. Narrow regression
kpi a/b + report g/h 23, aggregate a-c + employee/agent/
counter 36, report a-f 42 passed (`--noconftest`,
high-load labelled; terminal by CI). Ruff F,E9 clean.
Premerge script not in sparse tree, not run, stated.

Residual: stock bad rows cleaned on read, not rewritten or
deleted (Hughes-approved deletion needs backup + list +
CI-green round; none deleted here). Deployment note:
submitted now covers pending/running work, shadow goal
spellings are one goal, garbage goal state is ignored,
stored string/bool/float counters read 0.
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
