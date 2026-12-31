# Patrol takeover77 ordered-set real run 2026-12-30
- ordered-set 4.1.0 isolated target install/run; MIT-LICENSE sdist read (Copyright 2012-2022 Elia Robyn Lake). Already transitive in uv.lock, promoted direct, registered.
- Single exit src/common/ordered_unique.py; guard tests/test_patrol_ordered_set.py red (lib absent) -> 2 passed --noconftest with isolated target; blind draw 200 vs dict.fromkeys 0 disagreement.
- Pitfalls blocked: bool/int/float silent collision, str splits chars, unhashable raises, mixed kinds.
- 配套 same batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/LICENSE-INVENTORY/SBOM regen.
- Daily/frontend entry owed: half-finished, not repayment.
