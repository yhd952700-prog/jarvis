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

## glob-check-b residual shapes

Scope: glob residual exact/secret/unbounded shapes; first batch
literal cleanup/KeyRing and path-check relpath alias judgement not
redone. Probe only temp dirs proved every defect; guard
tests/test_glob_check_b_20261227.py red 7 -> green 7.

True defects fixed (sole authorities path_value glob judgement +
path_glob protected match, garbage reads protected):
1. Pattern-side Windows alias spellings (`data/state.db.`,
   `data /state.db`, `data/state.db:ads`, `*.pem.`) did not protect
   the same file the relpath side already normalised. Pattern
   segments now alias-normalise identically.
2. NFC/NFD spellings split one visual name both ways; both sides
   NFC-normalise.
3. Invisible/control/secret-shaped relpath/pattern read
   unprotected; glob judgement now refuses them (protected).
4. Drive/UNC/tilde/absolute relpaths (`C:/data/...`, `//host/...`,
   `~/data/...`, `/etc/passwd`) bypassed protection; they read
   protected, as does a drive-form pattern.
5. Unbounded segment/pattern counts (500 segments x 200 patterns
   ~1.6s of ancestor globmatch); caps 128 segments / 1024 patterns
   read protected beyond.
6. literal_glob_pattern_or_none accepted slash/traversal/ADS/
   trailing-dot/reserved names, building cleanup patterns that
   leave their directory; the literal name must be one judged
   component (literal `a[1].db`/`key*` cleanup contract kept).
7. Restic restore reconciliation used the manifest basename as a
   glob pattern (`a[1].txt` matched sibling `a1.txt`, missing its
   own file or proving restore from the sibling); it now delegates
   to the literal authority, garbage reads missing fail-closed.

Validation: guard 7 passed; narrow regression guard+first batch+
path a/b+wcmatch equivalence+archive+atomic-c 78 passed / 1 red
separation-audit, stash baseline same red in sparse tree
(--noconftest, high load, terminal CI authoritative); ruff F,E9
clean; tests zero deletion.
Residual: stock bad rows read-side refusal only, not rewritten or
deleted (Hughes approved deletion needs backup+list+CI-green
round; no data deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine alias behaviour, real restic binary/account.
