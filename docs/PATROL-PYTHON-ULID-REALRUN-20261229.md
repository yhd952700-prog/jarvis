# Patrol python-ulid real-run 2026-12-29 (takeover28)

- Library: python-ulid 4.2.0, MIT (LICENSE original read in wheel:
  Copyright (c) 2017 Martin Domke). No prior direct dependency,
  src had zero ulid imports.
- Single exit: `src/common/sortable_id.py` -- 26-char ULIDs
  (lexicographically sortable, millisecond timestamp embedded)
  plus timestamp extraction, fail-closed on bool/non-number/
  negative/non-finite/overflow timestamps and non-str/wrong-
  length/non-canonical text. Random UUIDs stay `ids.py`, short
  numeric IDs stay `short_id.py`; rejected hashids this round
  (same short-ID job as sqids) -- dual-authority risk. A ULID
  reveals creation time; not encryption.
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`, +sqids
  neighbour 6 passed; blind draw seed20261229 50 random
  timestamps round-trip within 1ms and sort order matches;
  ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
