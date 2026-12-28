# KPI-CHECK-C 20261228

Scope: KPI residual consistency/identity shapes — fleet bots
section, cleaned KPI row, employee stats row, KPI producer,
pool aggregate, roster stats row. KPI first batch/b, report
a-i and aggregate a-d judged surfaces not redone; probe only
in a temp directory, all defects probe-proven. 24 opponents
mockery stays on until it flips to awe (Hughes order).

Sole authority: `src/common/report_value.py`
(`clean_kpi_report_row`, `clean_employee_stats_row`,
`report_mapping`); employee/fleet/gateway faces delegate, no
second copy. The producer row now judges through the same
cleaner instead of a local reconciliation copy.

True defects fixed:
1. Fleet bots section echoed raw `str()`/`int()` identity
   and counters: container name repr, string/bool/negative/
   huge counts, submitted below terminal, a garbage count
   crashed the whole section, shadow duplicate bots
   double-counted. Identity/counts now judge by the report
   authority, submitted reconciles upward, one bot per
   judged identity, scan bounded (100000 in, 10000 out).
2. Per-agent avg latency rode beside zero completed+failed
   work (an average over nothing); reads 0 like the
   producer. Agent types beside judged stats never read
   empty (claimed types keep, else derive from stats).
3. Case/shadow agent ids (`a` beside `A`) double-counted
   in the cleaned row, the producer and the pool registry;
   `report_mapping` folds shadow spellings, first row wins.
4. Employee stats submitted below completed+failed+queued
   hid queued work; submitted reconciles with the queue.
5. Roster stats row counted raw registry/queue lengths
   (garbage/duplicate/shadow rows); counts judged
   identities/ids only.
6. Pool KPI dropped pending/running totals beside a
   submitted total that includes them; pool now reports
   `total_pending_tasks`/`total_running_tasks`.

Guards: `tests/test_kpi_check_c_20261228.py` red 6 -> green
6. Narrow regression and ruff recorded in the journal
(`--noconftest`, high-load labelled; terminal by CI).
Tests zero deletion.

Residual: stock bad rows cleaned on read, not rewritten or
deleted (Hughes-approved deletion needs backup + list +
CI-green round; none deleted here). Deployment note: fleet
bot counts/identity now judged (garbage counts read 0,
submitted covers terminal), case-shadow agent/employee ids
are one identity, stats submitted covers queued work, pool
KPI gains pending/running totals. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine,
real accounts.
