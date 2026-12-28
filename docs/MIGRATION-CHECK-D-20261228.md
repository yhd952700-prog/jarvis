# MIGRATION-CHECK-D 2026-12-28

Scope: migration residual new shapes (plugin/startup/shadow
consumers of the sole authority `src/common/migration_value.py`).
Migration a/b/c, compat a/b judged surfaces not redone.
Probe first, temp dirs only. 24 opponents mockery stays on
until it flips to 变态真狠 (Hughes order).

Defects (probe-verified) and fixes:
1. `judged_time(10**400)` crashed float conversion; `1e308`
   far-future/past epochs rode as join times. Now bounded
   before conversion (year 1..9999 epoch), -0.0 normalized.
2. Evil containers ran hooks: `presence` evil list `__len__`,
   `params_or_none` evil Mapping, verdict evil notes laundered
   to `[]` by the judged copy. Now exact containers, raw notes
   judged first, params judged copy. `outcome_checks`/`roots`
   unbounded / garbage-prefix hiding: bounded scan collecting
   judged entries, shadow duplicates keep first verdict.
3. Edge/entity/encoded Space spellings (`(alice)`, `.alice`,
   `../alice`, `&#97;lice`, `alice:ads.txt`, `conin$`,
   `alice,`) posed as second Spaces. Now shape/edge judgement
   delegates to the principal identity authority. `path_or_none`
   shadow-blank/bidi/evil `__fspath__` crashed or rode; now
   exact bounded text, OWS-only padding.
4. `DATABASE_URL`: NBSP-prefixed SQLite URL silently read
   local, uppercase `SQLITE:///` silently skipped migration
   as unsupported, `#frag` rode into the filename. Now OWS-only
   strip, scheme case-insensitive, fragment/shadow-blank refuse.
5. Startup `_sqlite_query` built an unquoted URI: a DB named
   `a?b.db` opened a different new empty file `a` (revision
   read None, wrong file created). Now delegates `sqlite_ro_uri`.
6. Shadow membership merge: fullwidth `ｏｗｎｅｒ` ranked 0
   and the owner row was merged away under a member; shadow
   space spelling `ｓ１` left two memberships in one Space;
   secret-shaped principal rode the report `from`/`to`. Now
   role judgement delegates `parse_space_role`, space grouping
   delegates `member_space_id_or_none` (survivor space/role
   written canonical), report names secret/bidi withheld.

Guards: tests/test_migration_check_d_guards.py red 6 -> green 6.
Regression migration a/b/c/d + shadow + startup: 44 passed,
5 skipped, --noconftest labelled, CI terminal decides.
Ruff F,E9 clean. Tests zero deletion.
Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion needs backup + list + CI-green round).
Deploy note: far/garbage join times now conflict instead of
merging; shadow role/space rows merge to canonical owner/space.
Unverified: CI terminal, full conftest, resident old tree,
real alembic migration, Windows, real accounts.
