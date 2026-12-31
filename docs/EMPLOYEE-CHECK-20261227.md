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

## 续批 c (2026-12-28)

Scope: employee residual new shapes; first batch/b and
agent a-c judged faces not redone. Probe temp only.
24 opponents mockery on until 变态真狠.

Defects (probe-proven): synonym/non-ASCII namespace,
wrapped, leet-reserved and labelled bank/pin entries rode
capabilities/prompts/memory keys/run ids beside the bare
name (spaced token spellings too); labelled bank/pin text
rode bounded/goal/task/activity/response text; wrapped/
leet/dot outcome and risk words read phantom unknown;
bank_account/pin_code keys and shadow keys (4uthor beside
author) rode the cleaned record/response.

Fix: sole authority src/common/agent_value.py -- entry/key
refusal delegates namespace to compliance/mascot, labelled
text to mascot, leet-reserved to catalog, edge to principal;
bounded/goal text labelled refusal (lifecycle task text
配套 same delegation); outcome/risk shadow reads the true
word via retention (digit-bearing names keep digits);
record clean drops privacy plaintext keys and namespace/
shadow duplicate keys, first spelling wins, Name/author/
token_count keep. Bare email/AT&T/cafe/read:docs/llama3:8b
and topic prose keep.

Guard: tests/test_employee_check_c_20261228.py red 5 ->
green 5; regression employee a/b/c + member-m 20 passed /
1 red (goals counter, clean baseline tree same red,
pre-existing), agent b/c + employee b/c 15 passed after
Name-key narrowing (--noconftest, high-load labelled;
terminal by CI); ruff F,E9 clean; premerge script not in
sparse tree, not run, stated honestly; tests zero deletion.
Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows, real provider/account.
