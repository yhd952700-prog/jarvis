# Patrol real-run: python-slugify (2026-12-29, line6 takeover2)

- Direction check: croniter (predecessor pick) is already the sole cron
  authority in src/tasks/routines.py + pyproject since D-R4; adding a
  second exit would duplicate authority. Switched to python-slugify,
  not previously present.
- Library: python-slugify 10.0.1, MIT (LICENSE original read,
  Copyright (c) Val Neekman @ Neekware Inc.). Direct dependency in
  pyproject, NOTICE entry, single exit src/common/slug_text.py.
  Lock/requirements/SBOM regeneration owed to merge coordinator.
- Real run (isolated venv): slugify('Héllo Wörld! 我的 文件 2026')
  = 'hello-world-wo-de-wen-jian-2026'; empty -> '' (exit maps to None).
- Guard: tests/test_slugify_realrun_guard.py red (collection error,
  module missing) -> green. Narrow --noconftest labelled; CI terminal
  / full conftest / Windows / Hughes visual unverified. Daily entry
  not wired: library layer only, not repayment of old four.
