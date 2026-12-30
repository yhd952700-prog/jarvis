# Repay item 4: legacy src.audit overlap face truly deleted (2026-12-29)

Hughes:「叫他们欠的账一条条还给我们」item 4 = 196 old APIs /
102 overlap surfaces, delete face by face; judgement/count/plan is
not repayment, true deletion is.

## Measured first

- Deprecated ops in openapi.yaml: 0 (proof43 finished that pile).
- Duplicate route registrations (same method+path): 1140 routes,
  0 duplicates.
- Legacy surfaces /v1/spaces, /v1/team, /v1/employees still have
  live callers (tray, dispatcher, frontend) -- NOT deleted here,
  still owed, stated not hidden.

## Truly deleted this batch (1 face)

`src/audit/` legacy compatibility layer -- `__init__.py`,
`export.py`, `models.py`, `store.py`, 768 lines -- overlapping the
authoritative `src.kernels.audit` (SQLite + hash chain). Zero
runtime callers; only references were the HC-02 chain in
`scripts/verify_p08_hash_chain_sig_alg.py` and quickstart self-check
lines, both removed/updated same batch (quickstart + production
runbook now point at the sole authority). Historical audit docs
left as history.

## Evidence

Guard `tests/test_repay4_legacy_audit_delete_guard.py` first red 2,
then green 3 (`--noconftest` labelled): package gone and not
importable, no runtime references, kernels audit chain importable (designed tamper-evident; runtime integrity currently UNVERIFIED — forked chain, pending independent verification).
`scripts/verify_p08_hash_chain_sig_alg.py` real run 20/20 passed
(remaining HC-03/04/06/07 chains). Ruff F,E9 clean.

## Still owed (item 4 remainder)

Legacy /v1/spaces + /v1/team + /v1/employees (live callers, clear
conditions in `src/observability/api_usage.py` LEGACY_SURFACES);
102-surface B1 Activepieces gated on formal package; public sync +
CI green (line 1) -- merged locally only is half-finished, not
repayment until pushed and CI green. Old four still owed.
