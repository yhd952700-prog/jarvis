# MIGRATION-CHECK-B 2026-12-27

Scope: startup migration (`src/upgrade/startup_migration.py`) +
p08 hash-alg stamp script residual. Plugin/file-space/retention/
shadow/upgrade migration covered earlier, not redone. Probe first.

Defects (probe-verified), judgement extended in sole authority
`src/common/migration_value.py` (revision/path/roots/declared-alg/
outcome, delegating plugin_id/chain judged_alg/true_flag):
1. p08 `apply="false"` wrote the stamp; container/banana
   `hash_alg` read ALREADY-DECLARED and rode secret repr; container
   path crashed; bare-string roots walked single characters.
   Now flag only real True, alg only known names (garbage re-stamps
   sha256), path/roots judged.
2. `revision_of` returned int 123 and arbitrary first of multi-row.
   Now single judged revision id or None (fail closed).
3. `manifest` container crashed, symlinks hashed outside files.
   Now judged root (ValueError), symlinks skipped.
4. `ensure_data_migrated` container data_dir crashed TypeError;
   MigrationOutcome accepted container action / `"false"` checks /
   traversal revision. Now blocked honestly / outcome judged.
5. Static chain accepted `../evil` revision (backup-dir traversal);
   DATABASE_URL query rode into db path. Now revision judged,
   query stripped, %-encoded refused.
6. `_rollback` with missing snapshot moved data dir away then
   crashed. Now snapshot checked first, data untouched, False.

Guards: tests/test_migration_check_b_guards.py red 6 -> green 6.
Regression migration guards + p08c 15 passed; startup_migration
4 passed/5 skipped/5 failed same before/after (sparse tree lacks
alembic/, pre-existing), --noconftest labelled, CI decides.
Residual: stored bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
real alembic migration, Windows.
