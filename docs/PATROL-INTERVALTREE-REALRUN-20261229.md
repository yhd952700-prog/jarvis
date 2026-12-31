# Patrol real-run: intervaltree (2026-12-29, line6 takeover6)

- Direction check: intervaltree not previously present (no
  pyproject dep, no src/common exit, no overlap authority).
  No duplicate authority. Candidate rejected on direction
  check: grapheme 0.6.0 (MIT declared in metadata but no
  LICENSE file in wheel/sdist, Alpha status) - not taken
  without licence original. Trade is just one job, not
  singled out.
- Library: intervaltree 3.2.1, Apache-2.0 (LICENSE original
  read from wheel dist-info/licenses/LICENSE.txt). Direct
  dependency in pyproject, NOTICE entry, single exit
  src/common/interval_overlap.py (overlapping / point_hits /
  overlaps_any, half-open [begin, end), fail-closed None).
  Its sortedcontainers dependency is already a direct dep.
  Lock/requirements/SBOM regeneration owed to merge
  coordinator.
- Real run (isolated venv): events (9,10,会议) (10,11,健身)
  (9.5,10.5,重叠); overlap(9.75,10.25) hits all three,
  at(10) hits 健身/重叠 only (half-open), overlaps(11,12)
  is False.
- Guard: tests/test_intervaltree_realrun_guard.py red
  (collection error, module missing) -> green. Narrow
  --noconftest labelled; CI terminal / full conftest /
  Windows / Hughes visual unverified. Daily entry not
  wired: library layer only, not repayment of old four
  (CI red / real backend / Windows / package+Release).
