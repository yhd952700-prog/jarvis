# SBOM closure 2026-12-29 (line5 closure-sbom1)

Half-finished labelled owed: SBOM regenerated locally, not yet pushed
public / CI-verified. Old-API 6 faces still awaiting Hughes approval
(shown 2026-12-29 12:56 PST), not deleted, no unilateral delete;
export/recovery also await FILES ruling + Boss restamp.

## Evidence (real run, not paper)
- Probe: patrol 24 libraries in pyproject; 23 pinned in
  requirements.txt, striprtf not yet (patrol-closure-lock1 owns
  pyproject/uv.lock/requirements). Committed SBOM had 1040
  components, 21 patrol libraries missing.
- `scripts/generate_sbom.py --check` (tools-venv, cyclonedx-py):
  FAIL, committed 2060131B vs fresh 2145853B.
- Guard `tests/test_closure_sbom1_guard.py`: red 2 -> green 2.
- Regenerated `docs/compliance/sbom-cyclonedx.json`: 1069
  components; requirements pinned 306; native 8; ported 372;
  dual-engine 356; frontend 24; dev-gate 2; trimmed 1. Script
  verify: matches requirements+native+ported+dual-engine+frontend+
  dev-gate+trimmed exactly; uv.lock 521 agrees on shared packages.
- `--check` after regen: matches fresh generation, rc0.
- Neighbours `--noconftest`: guard + test_sbom_generation_e26 +
  test_dual_engine_pack_sbom = 23 passed (sparse tree needed full
  src/; earlier 2 reds were sparse-missing modules, not SBOM).
- Blind draw seed20261229: msgpack/babel/pypinyin/holidays/
  intervaltree req==SBOM; striprtf absent both (owed to lock line,
  guard goes red once it enters requirements until SBOM regen).
- rapidfuzz SBOM 3.14.7 = requirements pin (pyproject caps <4,
  opik constraint), not patrol's isolated 4.0.1 trial.

## Owed
- striprtf into lock/requirements (patrol-closure-lock1), then SBOM
  regen again.
- Push public + CI green (ci-watch singleton), Windows, Hughes eye.
