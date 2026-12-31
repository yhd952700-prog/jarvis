# Patrol emoji real-run 2026-12-29 (takeover31)

- Library: emoji 2.16.0, BSD-3-Clause (LICENSE original read
  in wheel: Copyright (c) 2014-2026 Taehoon Kim, Kevin
  Wurster). No prior direct dependency, src had zero emoji
  imports; no emoji identification/conversion authority
  existed.
- Single exit: `src/common/emoji_text.py` -- list emoji
  sequences with positions and shortcode names, demojize,
  emojize, strip; family ZWJ sequences, regional-indicator
  flags, variation selectors and skin tones count as one
  emoji. Fail-closed on non-str/oversized input. Grapheme
  segmentation stays uniseg, language identification
  py3langid, display width wcwidth/rich; no dual authority.
- Considered this round: jaconv 0.5.0 (MIT LICENSE original
  read, Copyright (c) 2014 Yukino Ikegami) -- Japanese kana
  conversion only, narrower category, deferred.
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`;
  blind draw seed20261229, 50 random emoji-sequence texts
  list/round-trip/strip all match; ruff F,E9 clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
