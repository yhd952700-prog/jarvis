# MIGRATION-CHECK 2026-12-27

Scope: plugin migration residual surface (dual-engine contract
`src/dual_engine/plugin_migration.py` + gateway adapter
`src/gateway/plugin_migration.py`). Retention migration,
shadow-principal migration and upgrade migration were covered by
earlier batches and not redone. TS judgement core untouched.

Defects (probe-verified) and fixes, sole authority
`src/common/migration_value.py` delegating plugin_value/gate_value:
1. Container space_id str()-rode as envelope identity; container
   method crashed unhashable; bare-string params crashed dict().
   Now label/method/params judged, neutral contract errors.
2. unwrap_response crashed on non-mapping and container error
   name/message rode repr (incl. secret fields) into exceptions.
   Now malformed response and error parts judged, no ride.
3. Facts: requires_internet="false" / network_calls="false" read
   True; garbage analysis crashed. Now only real True / real
   non-empty sequences count; garbage analysis reads empty facts.
4. Garbage TS verdict (unknown status, needs_network="false",
   bare-string notes) was accepted as migratable. Now verdict
   shape judged, garbage raises ValueError fail-closed.
5. Inventory metadata garbage rode rows (newline version,
   container description/author, bare-string categories/
   dependencies, container capabilities str()-ified) and could
   inject SKILL.md frontmatter on convert. Now meta labels/text/
   name lists cleaned; unknown plugin neutral ValueError;
   container plugins_dir ValueError.
6. sidecar_transport crashed on garbage outcome/request and
   container space_id. Now SidecarUnavailableError fail-closed.

Guards: tests/test_migration_check_guards.py red 6 -> green 6.
Regression dual-engine + s35: 19 passed, 4 failed pre-existing
sparse-tree environment (plugins/ absent; same failures on a
clean older tree), --noconftest, CI terminal decides.
Residual: stored bad rows not rewritten (deletion needs Hughes).
Unverified: CI terminal, full conftest, resident old tree,
real sidecar/plugins tree, Windows.
