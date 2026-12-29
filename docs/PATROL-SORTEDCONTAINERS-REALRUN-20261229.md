# Patrol real-run: sortedcontainers (2026-12-29, line6 takeover5)

- Direction check: sortedcontainers not previously present (no
  pyproject dep, no src/common exit; only rate_counting mentions
  stdlib bisect in a comment). No duplicate authority. Candidates
  rejected on direction check: tabulate (text_table/rich already
  owns table rendering), Jinja2 (template judgement already
  exists), wcwidth (rich cells already owns width). Trade is just
  one job, not singled out.
- Library: sortedcontainers 2.4.0, Apache-2.0 (LICENSE original
  read from wheel, Copyright 2014-2019 Grant Jenks). Direct
  dependency in pyproject, NOTICE entry, single exit
  src/common/sorted_container.py (sorted_list / rank_of /
  sorted_dict_items, fail-closed None). Lock/requirements/SBOM
  regeneration owed to merge coordinator.
- Real run (isolated venv): SortedList [5,1,3]+2 -> [1,2,3,5],
  bisect_left(3)=2, SortedDict items sorted, Chinese names
  sorted.
- Guard: tests/test_sortedcontainers_realrun_guard.py red
  (collection error, module missing) -> green. Narrow
  --noconftest labelled; CI terminal / full conftest / Windows /
  Hughes visual unverified. Daily entry not wired: library layer
  only, not repayment of old four (CI red / real backend /
  Windows / package+Release).
