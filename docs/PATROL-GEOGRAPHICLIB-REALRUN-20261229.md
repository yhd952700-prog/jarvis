# Patrol geographiclib real-run 2026-12-29 (takeover36)

- Library: geographiclib 2.2, MIT (LICENSE original read in
  isolated venv wheel: Copyright (c) 2012-2025, Charles
  Karney). No prior direct dependency, src had zero
  geodesic/haversine code and no WGS84 geodesic authority
  existed.
- Single exit: `src/common/geo_distance.py` --
  `geodesic_distance_m`, `geodesic_bearing_deg` ([0, 360),
  None for a point to itself instead of the library's 180),
  `destination_point`. Fail-closed: non-numeric/bool/
  non-finite coordinates, latitude outside [-90, 90],
  longitude outside [-180, 180], negative/absurd distance
  read None, never guessed. Unit conversion stays pint,
  sunrise/sunset stays astral; no dual authority. Rejected
  this round: geopy 2.5.0 (MIT, LICENSE read; bundles
  network geocoding surface we do not need), haversine
  2.9.0 (MIT, LICENSE read; spherical approximation, about
  1.5 km off Beijing-Shanghai vs geodesic).
- Evidence: isolated venv real install/run (Beijing-Shanghai
  1065846.489 m, equator degree 111319.491 m); guard red
  (module missing) -> green 3 passed `--noconftest`; blind
  draw seed20261229, 50 random point pairs match library
  direct output, symmetric, bearing+distance destination
  round-trips to target; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + `uv lock`
  + `uv lock --check` ok + requirements.txt regenerated per
  header command (see journal for package-level diff).
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
