# Repay item 4 next — legacy src.storage face truly deleted (2026-12-29)

Hughes: 欠的账一条条还. Item 4: old interfaces/overlap deleted face by
face; judgement/catalogue/count/plan is not repayment, true deletion is.

## Deleted this batch (one face)
- `src/storage/backends.py` (590 lines): old storage-backend face
  overlapping the authoritative `src.common.storage_value` +
  `src.common.atomic_write`. Whole-repo `git grep` for
  `src.storage` / `src/storage` / its backend class names found zero
  runtime references outside itself (checked src, tests, scripts,
  docs, pyproject).

## Not hard-deleted
Legacy HTTP surfaces `/v1/spaces`, `/v1/team`, `/v1/employees` still
have live callers (measured references 9/9/17); they are deleted only
after callers migrate, per Hughes instruction. Still owed.

## Evidence
Guard `tests/test_repay4_next_storage_delete_guard.py`: red 1 before
deletion, green after (`--noconftest` labelled narrow run).
Unpushed / CI unverified = half-finished, not yet repayment closure.
