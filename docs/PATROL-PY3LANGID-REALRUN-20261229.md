# Patrol py3langid real-run 2026-12-29 (takeover30)

- Library: py3langid 0.4.0, BSD-3-Clause (LICENSE original read
  in wheel: Modifications Copyright (c) 2021 Adrien Barbaresi;
  Original code Copyright (c) 2011 Marco Lui). No prior direct
  dependency, src had zero py3langid imports; no language
  identification authority existed.
- Single exit: `src/common/language_detect.py` -- top language
  plus ranked candidates with softmax-normalised probabilities
  (140 languages, offline model), fail-closed on non-str,
  oversized, letter-free text and bool/non-int/out-of-range
  limits. Grapheme segmentation stays uniseg, display width
  wcwidth/rich, text repair ftfy; no dual authority.
- Rejected this round: langdetect 1.0.9 (Apache-2.0 LICENSE +
  Cybozu NOTICE in wheel, but blind draw misread Traditional
  Chinese as Korean 0.571 vs zh-tw 0.429),
  lingua-language-detector 2.2.0 (Apache-2.0, accurate incl.
  Malay vs Indonesian, but 292MB installed -- formal-package
  bloat). Known limit stated: very short text unreliable,
  Malay may rank as Indonesian.
- Evidence: isolated venv real install/run; guard red (module
  missing) -> green 4 passed `--noconftest`, +uniseg neighbour
  7 passed; blind draw seed20261229 (see journal); ruff F,E9
  clean.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
