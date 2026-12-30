# Repay item 4 next2: src/sre overlap face truly deleted (2026-12-29)

Hughes:「叫他们欠的账一条条还给我们」item 4, face by face;
judgement/count/plan is not repayment, true deletion is.

## Measured first

- Legacy /v1/spaces + /v1/team + /v1/employees still have live
  callers (gateway mounts, frontend, dispatcher) -- NOT hard-deleted,
  migrate callers first, still owed.
- Package scan of src/* runtime references: src/sre had zero
  production callers; its own docstring admitted "neither is
  currently wired to a production caller". Backup authority is
  src/backup + scripts/ops/backup.py.

## Truly deleted this batch (1 face)

`src/sre/` -- disaster/backup.py (295) + scaling/scaling.py (90) =
385 lines, plus its tests (tests/sre/test_disaster_backup.py,
scaling cases in tests/load, disaster cases in backup-check).
tests/sre/test_ops_backup.py tested the surviving
scripts/ops/backup.py, so it was moved to tests/test_ops_backup.py,
not deleted. Dedup guards f/j/m updated to assert the names are
gone; m also fixed a stale StorageEntry assertion left by the
previous src/storage deletion.

## Evidence

Guard tests/test_repay4_sre_delete_guard.py first red 3, then
green; backup-check + dedup f/j/m green (--noconftest labelled);
ruff F,E9 clean on touched files. tests/load cost import and
tests/test_ops_backup config.production import fail under sparse
checkout / pre-existing path bug, not this batch -- labelled, not
hidden.

## Still owed

Legacy three faces (live callers), B1 formal-package gate, public
sync + CI green (line 1). Merged locally only is half-finished,
not repayment until pushed and CI green. Old four still owed.
