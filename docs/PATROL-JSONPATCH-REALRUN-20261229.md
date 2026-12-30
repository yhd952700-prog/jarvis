# Patrol jsonpatch real-run 2026-12-29 (takeover19)

- Library: jsonpatch 1.49, BSD-3-Clause (LICENSE original read in wheel, Copyright (c) 2011 Stefan Kögl)
- Single exit: `src/common/json_patch.py` (`make_json_patch`/`apply_json_patch`, fail-closed None, input not mutated)
- Direction check: no jsonpatch direct dep/exit and no RFC 6902 patch make/apply in src before (transitive in uv.lock only); deepdiff stays diff-report authority, no dual authority; validators/tqdm/pycountry rejected (dual authority / MPL / LGPL)
- Real run: isolated venv install, guard red module-missing -> green 3 passed --noconftest; blind draw seed20261229 random 50 roundtrips vs upstream ok (blind caught root-None replace, fixed)
- Lock closure same batch: pyproject direct dep + uv.lock + requirements.txt regenerated same batch, not left to merge coordinator
- Owed (half-finished, not repaid): daily entry (workbench) not wired; SBOM regeneration owed; CI terminal/full conftest/Windows/Hughes visual unverified
