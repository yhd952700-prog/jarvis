# Patrol takeover76 immutabledict real run 2026-12-30

Basis: src/common/frozen_mapping.py (single exit, guard tests/test_patrol_immutabledict.py).

immutabledict 4.3.1 MIT (LICENSE read in isolated target,
Copyright 2020 Corentin Garcia) direct dependency.
Single exit `src/common/frozen_mapping.py`: freeze_mapping/
is_frozen fail-closed (nested mutable leak, unhashable values,
duplicate pair keys, non-str keys, oversized -> None).
Real run: frozen hash stable across key order, assignment
TypeError, blind draw 200 vs dict semantics 0 disagreement.
Guard tests/test_patrol_immutabledict.py red (module missing)
-> 2 passed --noconftest labelled. Same batch: pyproject,
uv.lock, requirements, NOTICE, oss-registry used=yes,
LICENSE-INVENTORY 354 unregistered 0 check ok, SBOM 1117
check ok. Daily/frontend entry not connected: half-finished,
owed. Not pushed public, CI unverified.
