# Patrol base58 real-run 2026-12-29 (takeover26)

- Library: base58 2.2.0, MIT (COPYING original read in wheel:
  Copyright (c) 2015 David Keijser). No prior direct dependency,
  src had zero base58 imports.
- Single exit: `src/common/base58_codec.py` -- Base58 encode/decode
  plus checksum variants, fail-closed on empty/non-bytes/non-str/
  whitespace/off-alphabet/bad-checksum, size-capped both ways.
  Base64 stays `base64_codec.py`; rejected isodate this round
  (ISO8601 sole authority already `iso_time.py`/dateutil) and
  tabulate (text table sole authority already rich-backed
  `text_table.py`) -- dual-authority risk.
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`; blind draw
  seed20261229 random round-trips; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
