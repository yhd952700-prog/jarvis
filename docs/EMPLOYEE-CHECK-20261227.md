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
