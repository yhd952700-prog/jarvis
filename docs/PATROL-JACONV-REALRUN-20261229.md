# Patrol jaconv real-run 2026-12-29 (takeover33)

- Library: jaconv 0.5.0, MIT (LICENSE original read in
  isolated venv wheel: Copyright (c) 2014 Yukino Ikegami).
  Deferred in takeover31 as a narrower category; no prior
  direct dependency, src had zero jaconv imports and no
  hiragana/katakana conversion authority existed.
- Single exit: `src/common/kana_text.py` -- hiragana to
  katakana, katakana to hiragana, kana to romaji, and
  fullwidth/halfwidth conversion (kana + ASCII + digits).
  Fail-closed on non-str/oversized input. Grapheme
  segmentation stays uniseg, language identification
  py3langid, emoji conversion emoji, display width
  wcwidth/rich; no dual authority.
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`;
  blind draw seed20261229, 50 random kana strings
  round-trip/romaji/width all match; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
