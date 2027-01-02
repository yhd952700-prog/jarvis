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

Operator scripts batch 1 (database-f93d236e8785, 2027-01-01):
six of the ten pinned scripts now have a real Actions face in
`.github/workflows/operator-scripts-e2e.yml`, each step asserting
its evidence line (guard
`tests/test_operator_scripts_e2e_workflow_guard.py`):

- `bench_audit_chain --quick` (BENCH_AUDIT_CHAIN_EVIDENCE,
  verified_rows=500 asserted),
- `forensics_evidence_store_pollution` on a seeded synthetic
  store (FORENSICS_EVIDENCE; absent-store NOT FOUND empty run
  rejected in-step, store sha256 byte-identical after),
- `log_leak_scan --self-test` negative control + seeded clean
  scan (LOG_LEAK_SCAN_EVIDENCE),
- `upgrade_drill` alembic 006 -> head -> downgrade -> failure
  rollback (UPGRADE_DRILL_EVIDENCE, all checks PASS asserted),
- `audit_chain_key_e2e` re-aimed from deleted register/login to
  loopback local-session owner contract, login-event check now
  action=local_session/target=owner (AUDIT_CHAIN_KEY_EVIDENCE),
- `lifespan_live_smoke` real gateway mounts + headless
  desktop/mobile zero-pageerror via playwright chromium in the
  project venv, JARVIS_SMOKE_HEADLESS_PYTHON override, missing
  interpreter still fails (LIFESPAN_SMOKE_EVIDENCE).

VERIFIED 2027-01-01 (database-f93d236e8785): run `53247523557`
success @`08b1f64b2`, all six steps green with evidence lines
BENCH_AUDIT_CHAIN_EVIDENCE rows=500 verified_rows=500
bytes_per_row=671.74, FORENSICS_EVIDENCE events=12 principals=3
store sha256 unchanged, LOG_LEAK_SCAN_EVIDENCE self_test=PASS
clean_hits=0, UPGRADE_DRILL_EVIDENCE checks=20/20,
AUDIT_CHAIN_KEY_EVIDENCE checks=49 failed=0,
LIFESPAN_SMOKE_EVIDENCE passed=23 total=23 (headless
desktop1440/mobile390 zero pageerrors).

Operator scripts batch 2 (database-28b0e31a6d0d, 2027-01-01):
two more scripts re-aimed and wired into the same workflow,
each step asserting its evidence line (guard extended same
batch). VERIFIED 2027-01-01: run `53253584929` success
@`efec16236`, all eight steps green incl. audit traceability
39/39 (target field populated after the projection-truncation
fix: identity keys survive the 20-key cap, run `53252472888`
root cause) and usage ledger reconciliation:

- `audit_traceability_e2e` re-aimed from the deleted
  multi-account tree to loopback local-session owner/employee
  scope (hire/assign/delete/export traceability, boundary,
  tamper detection, 200-op retention; register/login asserted
  404) -- AUDIT_TRACEABILITY_EVIDENCE.
- `usage_ledger_reconciliation` re-aimed to owner contract +
  in-process stub provider on the Ollama wire shape with
  deterministic provider usage (11/7 tokens, estimated=0;
  timeout/401/429/budget/foreign-key rounds add no rows;
  ledger-audit correlation join) -- USAGE_LEDGER_EVIDENCE.
  This is explicitly NOT a real Ollama `qwen2.5:3b` model
  claim; a real-model run remains a local-machine check.

Still PINNED NOT_VERIFIED, per-script disposition (batch 3
seeds in the scheduler pool):

- `local_attack_surface_e2e`: core checks are Windows-only
  (win32security DACL readback, named-pipe identity) plus stale
  register/login. A Linux partial run skipping the DACL/pipe
  core would be fake green. Unlock: windows-runner workflow +
  owner re-aim.
- `measure_coldstart_fsync`: bench numbers are filesystem-class
  dependent by its own docstring (work dir must share the real
  data filesystem, /home btrfs + user quota; CI overlay numbers
  are meaningless as capacity evidence). Unlock: recorded run
  on target-class filesystem, not a CI claim.

Raw-ceiling / never-imports-src / cross-tree bare connects inside
them stay terminal dispositions (census batch9, 13 calls), not
migration debt. Migrated connection faces remain regression-
pinned in `tests/test_h_bare_connect_fk_audit.py`.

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
nobody has), two operator scripts still pinned (item 2 batch 3;
six batch-1 faces VERIFIED run `53247523557`, two batch-2 faces
VERIFIED run `53253584929`), whole-CI terminal +
knowledge-converge collection (items 3/6, ci-watch / Actions).
PG concurrency (item 4) closed by run `53246896700` above.
Seven-debt repayment is not claimed.
