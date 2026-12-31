# POOL-CHECK-D 20261228

Pool residual new shapes; sweep/bounds/c judged faces not
redone. Probe first (temp only), guard
`tests/test_pool_check_d_20261228.py` red 5 -> green 5.

## Defects fixed
1. Ideographic full stop (`alice。bob`) was a second
   employee/endpoint identity beside `alice.bob`, and
   NBSP/ideographic-space-wrapped names read the true
   identity. Folded to one dotted identity; only OWS may
   wrap (`agent_value.pool_employee_key`,
   `failover_value.endpoint_id`). OWS wrap/café kept.
2. Garbage/empty task rows ate the raw 10000 cap and hid
   the real task; garbage registry rows filled the registry
   cap and hid the real employee in distribute. Bounded
   wide scan collecting judged rows only
   (`agent_value.pool_task_rows`, `AgentPool.distribute_workload`).
3. Quoted-printable secret (`=73k-...`, `sk=2D...`) rode
   task rows while encoded spellings refused. Bounded QP
   decode judged in `distill_value.secret_shaped` sole
   authority; `a=20b` prose kept.
4. Tampered ExportPool `worker_history` kept secret entries
   as diagnostics. Only judged `jarvis-export-<n>` names
   ride, last 256 (`semaphore_value.pool_history_judged`).

## Verification
Guard red 5 -> green 5; pool c+d 10 passed; agent-c/
employee-b/semaphore-c 15 passed (`--noconftest`, sparse/
high-load; distill-b 6 red are sparse-tree missing-sidecar
baseline, terminal state per CI); ruff F,E9 clean;
premerge script not in sparse tree, not run. Tests zero
deleted. Stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
