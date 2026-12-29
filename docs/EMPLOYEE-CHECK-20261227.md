# EMPLOYEE-CHECK 2026-12-27

Scope: Employee/AgentPool residual faces (execute/distribute/
goals/pool/probation/stable_id); aggregate_results,
aggregate_pool_kpi, KPI/report, lifecycle and agent-check
already judged, not redone. Probe first.

Defects (probe-proven): bare-string task list char-split into
KeyError, unhashable task id crashed, garbage timeout crashed
(str) or fake-timed-out (negative); container result secret
rode into task record, exception text rode results; bare-string
depends_on never met, garbage agents registry crashed
distribute, tampered task_queue crashed add_task; bare-string
goals substring membership, tampered goal counter crashed;
deleted task id reused overwriting a live task; bare-string
pool registry crashed, pool exception text rode; probation
shallow copy aliased nested secret, tampered employee_id rode
stable_id; tampered execute counters/lists failed a good task.

Fix: judged helpers in src/common/agent_value.py (sole
authority, secret-drop delegates log_value, counters delegate
count_value); execute/distribute/goal/pool faces fail-closed
neutral, bare caller string is one id, internal tampered lists
read empty, result rows plain-dict secret-dropped, exception
type name only, task ids never reused over live tasks.

Guard: tests/test_employee_check_20261227.py red 6 -> green 6;
regression employee+ai_employee+agent-check 15 passed,
aggregate-b+probation 14 passed (--noconftest, high-load
labelled; terminal by CI); ruff F,E9 clean.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real account.

## 续批 b (2026-12-28)

Scope: employee residual new shapes; first batch/agent a-c/
lifecycle/pool/kpi judged faces not redone. Probe temp only.
24 opponents mockery on until 变态真狠.

Defects (probe-proven): percent/escape entry spellings
(`%61lpha`, `\u0061lpha`, `%74ask_0`, `%67eneral`, `%72ead`)
rode beside the bare name as a second identity in
capabilities/agent_types/depends_on (percent dependency never
met); prompts percent shadow key rode beside exact and
100001 invalid rows hid the real prompt past the scan slice;
Agent.execute returned the provider response raw (container
secret keys and secret text rode to the caller, while
execute_tasks already cleaned its row); add_tasks evil
list/dict subclasses crashed with their secret and rows were
unbounded; encoded outcome (`compl%65ted`) rode the
last-activity record and read phantom idle.

Fix: sole authority src/common/agent_value.py -- entries/
prompts percent/escape spelling normalizes to the true entry
(entity spellings still refuse, agent-check-c), prompts
cheap pre-screen + wider bounded scan, outcome_judged reads
the true word, response_clean judges provider response like
a result record, judged_task_rows exact containers bounded
scan. Employee faces consume; no second copy.

Guard: tests/test_employee_check_b_20261228.py red 5 ->
green 6; regression employee b/first + agent four batches
35 passed (--noconftest, high-load labelled; ai_employee/
entities collection red is sparse-tree missing error_types
baseline, terminal by CI); ruff F,E9 clean; premerge script
not in sparse tree, not run, stated honestly; tests zero
deletion. Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows, real provider/account.
