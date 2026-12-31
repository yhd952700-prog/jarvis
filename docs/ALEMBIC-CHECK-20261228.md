# ALEMBIC-CHECK 2026-12-28

Scope: database migration (alembic) residual new shapes —
`alembic/env.py`, `src/upgrade/startup_migration.py`, static
revision-chain parsing. Migration a/b/c/d, compat a/b judged
surfaces not redone. Probe first, temp dirs only. Judgement
stays with the sole authority `src/common/migration_value.py`.
24 opponents mockery stays on until it flips to 变态真狠
(Hughes order).

Defects (probe-verified) and fixes:
1. Corrupt or directory main DB read as `fresh_install`:
   `tables_of` swallowed sqlite errors into an empty set, so
   startup proceeded wounded on unreadable data. Now unreadable
   (`_tables_or_none` None), non-regular-file, and
   integrity-check failure all block startup plainly, data
   untouched. A truly empty file is still fresh install.
2. Garbage/multi-row/empty/NULL/shadow `alembic_version` read
   as unversioned legacy data and would be stamped 006,
   destroying its version state; a view posing as the version
   table read a revision. Now only a DB with no
   `alembic_version` object at all is unversioned; anything
   else unreadable blocks, never stamps.
3. Revision identity shadow spellings: padded `" 008 "` read
   as head, fullwidth `００８` rode as a second identity,
   `008;rm`/`(008)` were accepted ids. `revision_or_none` is
   now exact ASCII `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`.
4. `DATABASE_URL` query discarded: `?mode=ro` resolved to the
   plain path and the read-only URL would be written;
   `sqlite://host/...` / `sqlite:/...` read as unsupported and
   migration skipped wounded. Judgement delegates to
   `sqlite_url_refused`: malformed sqlite URLs block startup,
   well-formed non-sqlite URLs still skip as out of scope.
   `alembic/env.py` likewise judges env/config URLs via
   `database_url_or_none` and fails loudly, never echoing.
5. Alembic write URL unquoted: `sqlite:///<path>` parsed `?`
   as query and `#` as fragment, migrating a different file
   than the one revision-checked when the data path held
   those characters (`%` likewise). `_alembic_config` and
   `_run_alembic` now use `sqlite_url_for_path` (percent-quoted
   path identity).
6. External DATABASE_URL database crashed backup on
   `relative_to` and could never be rolled back (backup covers
   the data directory only). Migration of an external DB is
   now refused before any write; already-at-head external DBs
   keep working. Backup failure itself now blocks plainly
   instead of crashing.
7. Static chain parser guessed: duplicate `revision`
   assignment last-won, non-None `depends_on`/`branch_labels`
   were ignored, fullwidth revisions accepted, unbounded
   file count/size, symlinked version files read. All now
   return None (fail closed). The live chain parser likewise
   refuses merge (tuple)/shadow `down_revision` and broken
   chains block startup instead of crashing.

Deployment notes: a malformed/query sqlite DATABASE_URL now
blocks startup (fix the URL); an external main DB needing
migration must be moved into the data directory or migrated
manually after a manual backup; corrupt/version-garbage main
DBs block instead of fresh-install/stamp — restore from backup.

Verification: guard `tests/test_alembic_check_guards.py` red 6
then green 7; migration a/b/c/d + alembic guards 31 passed;
startup-migration 9 passed / 5 skipped (alembic extra absent
in this venv) — `--noconftest` under load, terminal state by
CI; ruff F,E9 clean; premerge script not in sparse tree, not
run, stated honestly; tests zero deleted (migration-b
`?mode=ro` expectation tightened to refusal).

Unverified: CI terminal state, full conftest, resident old
tree, real alembic upgrade in this venv (extra absent),
Windows real machine, real accounts. Stock bad rows are not
rewritten or deleted by this batch.
