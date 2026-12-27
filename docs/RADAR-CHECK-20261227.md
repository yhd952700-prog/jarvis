# RADAR-CHECK 2026-12-27

Scope: radar residual surfaces - ingest input shapes, store
path/save, fingerprint, TS outcome tamper, space owner
account, scan callables. signal-check-b stored signal/finding
rows, assess/goal/notify/collect shapes and TS judgement
cores (radar-ingest / radar-assessment) not redone; semantic
judgement stays TS authority, Python judges shape only.

Probe-proven defects, fixed via new sole authority
`src/common/radar_value.py` (text delegated to signal_value):
1. Container space/kind/label/file_path/favorable rode via
   str() repr (secret) into ledger; bare-string values split
   per character into a fake series; bool/NaN/Inf samples
   stored; interval container start/label rode. Now shape
   judged before IPC/ledger, neutral RadarError, zero write.
2. Container store path crashed TypeError; _save non-dict /
   bare-string findings crashed or char-split. Now judged
   RadarError before atomic-write import.
3. Fingerprint container path / garbage hasher crashed;
   container hasher return (secret) stored verbatim. Now
   judged path/callable/return, garbage reads None.
4. TS outcome tamper: verdict str/non-dict crashed, bool/99
   verdict fabricated risk findings, garbage plan fabricated
   watch, goal converted garbage mislabelled stalled,
   requires_approval="false" truthy. Now outcome codes
   judged true-int in valid range, garbage RadarError /
   skipped, approval only true True.
5. Space owner container principal_id str() became a fake
   owner account; garbage member rows crashed resolve.
   Now judged text rows only. Scan garbage notifier/hasher
   now read default instead of crashing per finding.

Verification: guards red 6 -> green 6; regression
radar+signal both batches+alert 31 passed, 2 red
pre-existing sparse tree missing watchfiles
(`--noconftest` labelled, CI terminal decides);
ruff F,E9 clean (see journal).
Unverified: CI terminal, full conftest, resident old tree,
real radar scan/notify, Windows. Stock bad rows not
rewritten (Hughes approved deletion with backup+list in
CI-green round; not deleted in this line).
