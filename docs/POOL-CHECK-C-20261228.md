# POOL-CHECK-C 20261228

Pool residual shapes; sweep/bounds/export-queue/halt/employee-b
judged faces not redone. Probe first (temp only), guard
`tests/test_pool_check_c_20261228.py` red 5 -> green 5.

## Defects fixed
1. `bounded_workers` evil int/float subclass `__int__` hooks
   crashed the judgement with their secret; `int()` coerced
   shadow spellings. Exact types only, canonical ASCII digit
   strings kept, garbage fail-closed/default via TS authority.
2. AgentPool case/fullwidth/human:/agent:/ADS/device spellings
   were second employees; registry unbounded (20000); evil
   dict/list crashed remove/distribute; split secret rode task
   rows. Canonical key via grant identity authority + casefold
   (`agent_value.pool_employee_key`), registry bounded 10000,
   exact containers, split-secret rows dropped (grant
   `_split_secret`). Café/Chinese/ZWNJ names kept.
3. ExportPool `worker_history` grew one entry per retired
   worker forever (now last 256); a tampered singleton object
   rode back to every caller (now judged, rebuilt).
4. ConnectionPool/endpoint shadow spellings were a second
   identity. `failover_value.endpoint_id` delegates grant
   identity + casefold; namespace/ADS/device/encoded refused,
   café/ZWNJ kept.

## Verification
Guard 5 passed; narrow regression pool/failover-b/c/semaphore-c
30 passed (`--noconftest`, sparse tree, high load; pool-sweep /
failover-guards sparse baseline reds are missing
`error_types`/portalocker in the sparse tree, not this batch).
Ruff F,E9 clean. Tests zero deletion.

Stock bad rows not rewritten/deleted. Unverified: CI terminal
state, full conftest, resident old tree, Windows real machine,
real accounts. Deployment: shadow employee/endpoint spellings
now fold to one identity or refuse; pool registry bounded.
