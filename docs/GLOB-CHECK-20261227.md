# Glob check 2026-12-27

Scope: literal filenames interpolated into glob patterns;
path_glob protected-path judgement (path-check) and avatar stem
(already sanitised) not redone. Probe only temp dirs, guard
tests/test_glob_check_20261227.py red (import + probe) -> green 5.

True defects fixed (sole authority src/common/path_value.py
literal_glob_pattern_or_none, garbage skips cleanup fail-closed):
1. atomic_write orphan-temp cleanup: target `a[1].db` deleted
   sibling `a1.db.*.tmp` and missed its own orphans.
2. encryption key-staging cleanup: target `key*` deleted sibling
   `keyXYZ.migrating.*` staging files.
3. secret_store staging cleanup: target `store[1]` rmtree-d
   sibling `store1.migrating.*` directory and missed its own.
4. KeyRing.from_directory built a glob from the directory path,
   so `ring[1]` loaded zero PEM keys (empty trust ring), garbage
   directory shapes crashed, and the PEM bytes were read twice
   so ring values were empty. Now literal Path glob, judged
   directory (garbage reads empty), single read.

Validation: guard 5 passed; narrow regression guard+path-check
+wcmatch equivalence+root_of_trust 64 passed / 3 red for missing
pyasn1 in this venv (timestamp tests, environment; --noconftest,
high load, terminal CI authoritative); ruff F,E9 clean.
Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; no data deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
