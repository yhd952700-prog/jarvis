# Patrol sqids real-run 2026-12-29 (takeover27)

- Library: sqids 0.5.2, MIT (LICENSE original read in wheel:
  Copyright (c) 2023-present Sqids maintainers). No prior direct
  dependency, src had zero sqids imports.
- Single exit: `src/common/short_id.py` -- short YouTube-like IDs
  from non-negative integers plus decode, fail-closed on empty/
  non-list/negative/non-int/bool/oversized input and empty/
  non-str/whitespace/off-alphabet text, size-capped. Random UUIDs
  stay `ids.py`, byte encoding stays `base58_codec.py`; rejected
  more-itertools this round (already sole authority chunking/
  windowing) -- dual-authority risk. sqids IDs are reversible,
  not encryption.
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`, +base58
  neighbour 6 passed; blind draw seed20261229 50 random
  round-trips; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
