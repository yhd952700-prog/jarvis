# DRIFT-CHECK 20261226

Scope: drift residual surface `src/selfupgrade/manifest.py`
(source_drift / release-lock verify) + `src/selfupgrade/models.py`.
mlops drift statistics (monitor-check), upgrade orchestrator
(upgrade-check), TOTP drift tolerance (totp-check) already covered,
not redone. Probe first, defects reproduced before fixing.
New sole shape authority `src/common/drift_value.py`
(text/flag/count/path delegate `upgrade_value`, sha256 delegates
`download_value`).

## True defects fixed

1. **Garbage manifest shapes crashed**: manifest/current/log/files
   non-dict, entries/entry non-dict, container target (unhashable),
   container sha256 (slice KeyError), bad JSON/UTF-8 all crashed
   verify. Now judged problems, ok=False, no container ride
   (seq/recorded-hash token fields no longer echo).
2. **Traversal read outside**: `target="../outside.txt"` hashed a
   file outside the lock dir and could pass; `source="../../..."`
   read outside the repo for drift. Relative paths now judged
   (no absolute/drive/`..`/`.`), contained-file check refuses
   symlink escape; traversal is a problem/drift, never a read.
3. **False-string flag**: `check_source="false"` ran the drift
   check. Only real True now.
4. **Models rode garbage**: `ok="false"`, bare-string
   source_drift/changed_lines/command (char-split join),
   container target/detail/output_tail, NaN added/duration,
   banana gate status. `__post_init__` judging in all four
   models; gate status whitelist, duration finite.
5. **Helpers crashed**: normalize_content container target /
   string data, relaxed_version_test container, verify_manifest
   container repo. Judged fail-closed; git_show commit/target
   judged (hex commit, contained relative path) before argv.

## Verification

Guard `tests/test_drift_check_20261226.py` red 7 -> green 7.
Regression selfupgrade 21 passed, 2 skipped, 1 failed
(`test_live_module_points_at_this_repo`: sparse worktree has no
release-lock checkout, paths untouched by this batch;
`--noconftest` under load). CI terminal is the final word.

Residual: stored bad rows judged on read, not rewritten
(deletion needs Hughes approval); CI terminal / full conftest /
resident old tree / Windows real machine unverified.
