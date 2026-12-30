# Patrol takeover79 jsonlines real run 2026-12-30
- jsonlines 4.0.0 isolated target install/run; BSD-3-Clause LICENSE.rst read (Copyright 2016 wouter bolsterlee). Transitive attrs already in uv.lock.
- Single exit src/common/jsonl_codec.py; guard tests/test_patrol_jsonlines.py red (lib absent) -> 2 passed --noconftest with isolated target; blind draw 200 vs stdlib json 0 disagreement.
- Pitfalls blocked: top-level null raises upstream (dump refuses None), blank lines, invalid JSON partial, non-serializable, NaN/Infinity tokens.
- Rejected this round: semver (dual-engine TS authority exists, second authority), bidict MPL, toolz/boltons overlap already rejected.
- 配套 same batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/LICENSE-INVENTORY 357 unreg0/SBOM 1120 regen checks ok.
- Daily/frontend entry owed: half-finished, not repayment.
