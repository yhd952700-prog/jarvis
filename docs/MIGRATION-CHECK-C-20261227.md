# MIGRATION-CHECK-C 2026-12-27

Scope: shadow principal migration residual surface
(`src/kernels/identity/shadow_migrate.py` + CLI entry shapes).
Plugin/startup/p08/file-space/retention migration covered earlier,
not redone. Probe first, temp dirs only.

Defects (probe-verified), judgement extended in sole authority
`src/common/migration_value.py` (backup/backend/time/superior/URI):
1. `apply="false"`/`1` wrote the migration; `backup=""` skipped
   the pre-write backup while applying. Now apply only real True,
   backup only exact False disables.
2. Container paths crashed; garbage `identity_backend` silently
   guessed JSON; sqlite backend on a JSON file / directory as DB
   crashed uncaught. Now paths/backend judged, unreadable surfaces
   report conflicts, nothing guessed or written.
3. Membership merge crashed on text join-times and mixed-type
   space ids, and `min()` crashed when all join times were NULL.
   Now unjudgeable rows conflict and poison their group (no
   merge/delete); null-time groups merge with earliest None.
4. Identity JSON: dict-shaped `humans` / list-shaped `accounts`
   read as silent zero, duplicate keys last-won, NaN accepted,
   unbounded read, non-dict entries dropped on write-back. Now
   bounded strict parse; garbage shape is torn_document.
5. Stored `allow_superior_key_use="false"` text loaded True; a
   rename re-sign would legitimize the privilege flip. Now only
   exact True / integer 1 grant it.
6. `?`/`#` in a DB filename was parsed as sqlite URI query
   (crash / wrong file). Now read-only URI quotes the path.
   Oversized canonical principals conflict instead of renaming
   into an invalid name; report names bounded, containers never ride.

Guards: tests/test_migration_check_c_guards.py red 6 -> green 6.
Regression guards + shadow + migration a/b: 24 passed, 5 failed
pre-existing sparse-tree sidecar absence (stash same red),
--noconftest labelled, CI terminal decides.
Residual: stored bad rows not rewritten/deleted; `_persistence`
own `bool(allow_superior_key_use)` read not this batch.
Unverified: CI terminal, full conftest, resident old tree,
real sidecar, Windows.
