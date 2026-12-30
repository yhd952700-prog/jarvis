# Patrol uniseg real-run 2026-12-29 (takeover29)

- Library: uniseg 0.10.1, MIT (LICENSE original read in wheel:
  Copyright (c) 2013-2024 Masaaki Shibata). No prior direct
  dependency, src had zero uniseg imports.
- Single exit: `src/common/grapheme_text.py` -- grapheme-cluster
  count/split/slice (family emoji, flags, combining marks stay
  whole), fail-closed on non-str/oversized text and
  bool/non-int/negative slice bounds. Display width stays
  wcwidth/rich, text repair stays ftfy; no dual authority.
- Rejected this round: grapheme 0.6.0 (old Unicode data, no
  licence file in wheel), graphemeu 0.11.0 (blind draw caught it
  splitting a regional-indicator flag after a line break),
  mido (TS midi judgement already exists -- dual-authority risk).
- Evidence: isolated venv real install/run; guard red (module
  missing) -> green 3 passed `--noconftest`, +python-ulid
  neighbour 6 passed; blind draw seed20261229 50 random cluster
  strings count/split/slice all match; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
