# danger-check 2026-12-27

Defensive hardening of host-command string-layer judgement
(`src/ai/host_command/danger.py`), resumed from the stale
2026-12-27 line (old claim released as superseded, re-claimed).

Probe first: guard `tests/test_danger_check_20261227.py` red
3 failed / 1 passed on integration head, proving plain-spelling
misses. After fix: 4 passed. Ordinary commands stay ordinary
(negative cases in the same guard).

Scope honesty: string-layer judgement only. Encoded or
child-generated commands remain out of scope by design, as
documented in danger.py. Unverified: CI terminal, full
conftest suite, Windows real machine.
