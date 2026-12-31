# Real job 28: calendar merge (2026-12-29)

Folder of iCalendar (.ics) files merged into one .ics, deduped by
UID (first wins, duplicates counted), VTIMEZONE once per TZID,
corrupt files recorded failed, non-.ics skipped, output inside
source / non-.ics output refused, manifest.json beside output
with per-file source SHA-256 and output SHA-256.

- Entry: `python -m src.cli calendar merge --src <文件夹> --out <输出.ics>`
- Code: `src/documents/calendar_merge_job.py`
- Mature code: icalendar (BSD-2-Clause, pyproject declared,
  NOTICE registered), zero copy, zero new dependency.
- Guard: `tests/test_real_job_calendar_merge_20261229.py`
  red (ModuleNotFound) -> green 2 passed; +sqlite neighbour
  4 passed (`--noconftest`, CI terminal unverified).
- Blind draw CLI (seed 20261229, isolated /tmp): converted=3,
  events=6, duplicates=1, failed=1, Chinese output name real,
  manifest SHA-256 recompute True.
- Frontend entry still owed with workbench line; not repayment
  of the old four (CI red / real backend / Windows / package).
