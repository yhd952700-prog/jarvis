# PATROL ASTRAL REALRUN 20261229 (line6 takeover12)

- Direction check first: no astral dep/exit in pyproject/NOTICE/src,
  no sunrise/sunset/solar authority in src/common, no dual authority.
  Rejected nearby: pycountry/num2words/nameparser (LGPL), mutagen
  (GPL) — restricted licences not taken; money_amount already owned.
- astral 3.2, Apache-2.0, LICENSE original read in wheel dist-info
  (Apache License Version 2.0), author Simon Kennedy.
- Single exit `src/common/sun_times.py` (sun_times / moon_phase,
  fail-closed None) + pyproject direct dependency + NOTICE.md.
- Isolated venv real run: Tijuana 2026-12-29 dawn 06:21, sunrise
  06:49, noon 11:49, sunset 16:51, dusk 17:18 America/Tijuana;
  moon phase 19.71.
- Guard red (module missing) -> green; blind draw seed 20261229.
- Library layer only; daily entry not connected, not repayment.
  Lock/SBOM regeneration owed to merge coordinator.
- Unverified: CI terminal, full conftest, Windows, Hughes visual.
