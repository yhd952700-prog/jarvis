# visual-baseline beauty6-b71 (2026-12-27)

Hughes nodded 2026-12-27 06:11 PST on the button + first-echelon
comparison ("好的 看起来不错"); b71 applies it sitewide. This is an
approved visual change, not a NO-VISUAL-CHANGE batch.

- Before/after comparison: `JARVIS-按钮第一梯队美化对比.html` and
  applied copy `JARVIS-按钮第一梯队美化对比-已换上.html` in
  `~/workspace/your_files/` (same position/layout both sides).
- Applied: buttons equal height (--ctl) same radius (--rd-12), hover,
  press scale(.97), focus ring, clear disabled; font tiers 18/14/12;
  cards radius/shadow/padding unified; status capsules one shape;
  avatar base/outline; scrollbar 6px thin.
- Unchanged: position, layout, shape (three zones / four entries),
  button names and destinations.
- Fixed-name rebuild: `JARVIS-工作台-真后端版.html` 12,828,465B
  md5 285dabc4, beauty6-b71 marker inlined once.
- Unverified: true-browser screenshots (no local browser binary /
  Chromium policy; pending CI artifact or software render), true
  backend/account, Windows/GPU. Guard
  `tests/test_beauty6_b71_tier1_sitewide.py` red 3 -> green 3;
  b5x+b6x+b7x 97 passed (--noconftest, high load, CI terminal pending).
