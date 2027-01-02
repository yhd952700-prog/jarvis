# H database NOT_VERIFIED terminal audit (database-9f2f03c0be0e)

Audited 2027-01-01 PST at recovery-branch HEAD `f255b1ef5`
(`recovery/ci-root-cause-20261231`). Sources: scheduler store
`.jarvis-autonomous/tasks.db` database-route evidence/review fields
(31 done + this task), repo guards/runbook, GitHub Actions run list
via `gh`. Every remaining NOT_VERIFIED item gets exactly one
disposition: VERIFIED (evidence run id), PINNED (blocker + unlock
conditions + guard), or OWED-BY-CI-WATCH (whole-CI terminal, not a
database-local claim). No item is silently dropped; the guard
`tests/test_h_not_verified_terminal_audit.py` fails if an item id or
its disposition marker disappears from this file.

## 1. cross-version backup restore — PINNED NOT_VERIFIED

- Item: `scripts/acceptance/backup_cross_version_e2e.py` needs the
  real 0.1.0 dist archive
  `dist/installer/_archive/20261107-mixed-0.1.0-and-0.1.1/jarvis-0.1.0.zip`.
- Re-checked this audit: no `dist/` in tree, tags only
  `pre-zeroaccount-retire-20261217`, `v0.4.6-recovered`,
  `workbench-visual-baseline-20261219`, GitHub Releases empty.
  Second blocker unchanged: stage-1 `seed()` contract is stale
  (real 0.1.0 gateway has register/login, no local-session).
- Unlock conditions (all four, from
  `docs/backup-restore-runbook.md` cross-version section): archive
  lands at pinned path with source+sha256 recorded and merge-gate
  passed; stage-1 contract re-aimed to 0.1.0 and truly run;
  workflow wiring push+PR with `CROSS_VERSION_HASH_EVIDENCE` line;
  same batch removes the NOT_VERIFIED pin and records the Actions
  run id.
- Guard: `test_cross_version_pinned_disposition` in
  `tests/test_backup_restore_e2e_workflow_guard.py` (all-or-nothing:
  partial re-attach fails).

## 2. Full script e2e (census batches 1-8) — SPLIT disposition

Covered by Actions true runs since the batch notes were written:

- backup acceptance trio + ops drill + alembic matrix + CLI restore
  + scale bench: `backup-restore-e2e` run `53229308767` success
  @`157db30e0` (SCALE_BENCH / CLI_RESTORE evidence lines).
- session scale (1000 sessions / 500k rows):
  `session-scale-baseline` run `53244288898` success @`8e3a0e17b`,
  slow_count=0.
- verify_metrics_persist on real Postgres: CI P0 ephemeral-DB job
  (postgres:16 service, alembic head + metrics write/read) plus
  `verify_metrics_persist.yml`; PG dual-track run `53103858695`
  success (database-55676139).

Still NOT_VERIFIED as full gateway-spawning script e2e (real-DB
regression faces passed in census guards; scripts referenced by
tests but no dedicated Actions face): `lifespan_live_smoke`,
`audit_chain_key_e2e`, `local_attack_surface_e2e`, `audit_traceability_e2e`,
`log_leak_scan`, `usage_ledger_reconciliation`,
`measure_coldstart_fsync`, `bench_audit_chain`, `forensics_evidence_store_pollution`,
`upgrade_drill`. Disposition PINNED: these are operator/forensic/
bench scripts, not product paths; their migrated connection faces
are regression-pinned in `tests/test_h_bare_connect_fk_audit.py`.
Unlock per script: wire into an Actions workflow with an evidence
line, or a recorded heavy local run — until then nobody may claim
full-e2e green for them. Raw-ceiling / never-imports-src /
cross-tree bare connects inside them stay terminal dispositions
(census batch9, 13 calls), not migration debt.

## 3. Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED

Database batches repeatedly recorded "CI terminal owed". Terminal
state at audit time (`gh run list --workflow ci.yml`, recovery
branch): latest run `53244287742` @`8e3a0e17b` in_progress; the
five before it cancelled by successor pushes; latest completed
terminal is failure `53218272052` @`59d14c24f`. So the whole-CI
terminal for current HEAD is NOT_VERIFIED and must not be claimed
green by the database route. Owner is the ci route / ci-watch
single instance; database guards enter CI collection like every
other test, and their local `--noconftest` passes (host-OOM
workaround, item 5) are not a CI substitute. Unlock: a completed
`ci.yml` run at a named SHA with conclusion success, recorded by
ci-watch; database then re-pins this section with that run id.

## 4. Postgres items — VERIFIED

- Dual-track verification: run `53103858695` success, alembic 011
  head, 73 tables, 13 CASCADE FKs (database-55676139).
- PG concurrency under the concurrent-write drill: VERIFIED
  2027-01-01 (database-d3b3ac4fc9fa). scripts/
  pg_concurrent_write_drill.py runs the same 6x50 hash-set drill
  as the SQLite face (database-93ee37a67ef8) against the CI
  PostgreSQL service in verify_metrics_persist.yml (dispatch) and
  ci.yml P0 Gate, fails closed on non-PG URLs, guard
  tests/test_h_pg_concurrent_write_drill.py same batch. Evidence:
  run `53246896700` success @`a6d43c4f2`, PG_DRILL_EVIDENCE
  postgresql 16.16, rows 300, per-space 100/100/100, fk_rejected
  6, race_winners 1, hash_set_equal true, rowset_sha256
  682065cda341b49e11c48a3dcd2f494cf71e92856f21babb25128a90ea3ecbbc
  (identical to the SQLite drill rowset). First dispatch run
  `53246757693` failed: ON CONFLICT arbiter index does not cover
  the PK, race loser raised UniqueViolation; fixed to bare
  ON CONFLICT DO NOTHING, guard pin updated same batch.

## 5. Local pytest host-OOM NOT_VERIFIED notes — SUPERSEDED, scoped

Several batches recorded "pytest local NOT_VERIFIED (conftest OOM
on 1.5-core host)" and proved guards via `--noconftest` /
direct-run. That remains the honest local method for guard files;
it is superseded as a coverage claim only where Actions faces
above truly run the same code. It does not upgrade item 3.

## 6. Smaller carried items — disposition each

- knowledge-converge fixture (database-ac7affb01753):
  NOT_VERIFIED locally (conftest OOM); covered only when CI
  collection runs it — same unlock as item 3, PINNED to CI
  terminal.
- old-data compatibility shapes (database-14405948): guard 4
  passed + prior 17 passed; the alembic-missing local skip is
  superseded by Actions alembic matrix in backup-restore-e2e
  (item 2). VERIFIED via that face; shapes guard stays.
- CLI full-manager local NOT_VERIFIED (database-164e1338ac8c):
  VERIFIED on Actions (dual-engine run `53164180312` success,
  CLI restore evidence in run `53229308767`).
- Acceptance migration/routes-diff stale contract
  (database-7074d72ee0a9): VERIFIED after re-aim, run
  `53199238776` success @`aeead2ca0`.
- ORM drift / autogenerate zero-ops (database-8021434b41bb):
  direct-run guards 8/8 with negative controls; pytest-in-CI part
  folds into item 3. PINNED to CI terminal for the collection
  claim only.

## Remaining after this audit

Exactly three live NOT_VERIFIED debts, each with owner + unlock:
cross-version archive face (item 1, needs a real 0.1.0 archive
nobody has), ten operator/forensic/bench scripts' full e2e
(item 2, per-script Actions wiring), whole-CI terminal +
knowledge-converge collection (items 3/6, ci-watch / Actions).
PG concurrency (item 4) closed by run `53246896700` above.
Seven-debt repayment is not claimed.
