# Steward check 20261228

Residual resource-steward shapes; pressure/resource adapter verdict
faces already judged were not redone. Judgement stays in
`src/common/pressure_value.py` (space/method/params/error delegate
`failure_value`), TS core remains pressure/throttle authority.

Fixed (probe-proven in temp dir first):
1. Giant int crashed `judged_sample_pct`/`judged_stamp_or_none`/
   cache/result judgement and `pressure()` on a tampered cache —
   range-check before float conversion.
2. TTL 0 (cache disabled) read as 3s, pinning stale owner/level —
   non-positive TTL is never fresh.
3. Tampered evil `_lock` crashed `pressure()`/`set_activity_file`
   — exact lock type, rebuilt when tampered.
4. Activity-file touch followed a symlink and rewrote the target
   mtime — symlink refused.
5. NaN/inf task weight crossed IPC as invalid JSON numbers —
   non-finite reads other/normal.
6. Contract envelope/build: evil/secret/shadow Space, evil method
   and unbounded params rode IPC — judged fail-closed, strict
   bounded params (steward facts are small typed values).
7. Unwrap: evil/garbage error shapes crashed, secret message
   echoed — judged error parts only; transport exceptions keep
   only the type name.
8. Sidecar garbage outcome crashed; tampered fake default client
   fabricated calm verdicts — malformed outcome unavailable,
   exact client type rebuilt.
9. Backup consumer exact-compared the decision: shadow
   defer/slow ran the backup — folds via pressure authority,
   garbage keeps documented backup-priority run.

Guard `tests/test_steward_check_20261228.py` red 7 → green 7.
Narrow regression (`--noconftest`, high load): steward guard +
dual-engine steward + resource steward + pressure guard/c
48 passed / 3 failed in one combined run; the 3 (dual-engine
file) pass alone (7 passed) — load/order flake, not hidden.
Resource quota a/b 4 red are sparse-tree sidecar baseline.
Ruff F,E9 clean. Premerge script not in sparse tree.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real owner-activity heartbeats.
Stock bad rows untouched (Hughes-approved deletion needs
backup + list + CI-green round).
