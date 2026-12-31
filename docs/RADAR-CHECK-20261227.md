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

## radar-check-b 2026-12-27 (residual b)

Scope: dual-engine radar contract faces (radar-ingest /
radar-assessment envelope/build/unwrap/transport/sidecar),
ledger save signals shape, scan goal-failure containment,
schedule pairs bound. Prior radar-check ingest/store/
fingerprint/assess-outcome/owner/scan-callable and
signal-check-b stored rows not redone; TS judgement cores
unchanged, Python judges shape only.

Probe-proven defects, fixed via sole authority
`src/common/radar_value.py` (delegates failure_value):
1. Both contracts: container space str() repr (secret) into
   IPC envelope; container method unhashable crash; bare
   params crash; secret params rode into IPC; non-mapping
   response / container error name+message repr crashed or
   echoed; transport/sidecar exception verbatim (secret);
   sidecar container space/method/payload rode, non-mapping
   outcome crashed. Now all judged fail-closed, error parts
   neutral, exceptions type-name only, malformed outcome
   typed unavailable. judge()/refusal params judged too.
2. _save bare-string signals wrote a ledger _load then
   rejects as corrupt (bricked). Now save shape rejects
   non-list signals before write, zero write.
3. scan_once goal_findings exception lost the whole scan
   (no findings saved). Now contained as one error finding
   (type name only), scan completes and saves.
4. assess_schedule TS pairs unbounded duplicates (5000
   identical findings). Now judged_pairs dedupes + caps 200.

Verification: guards red 7 -> green 7; regression radar
both batches + opportunity + dual contracts + signal both
batches 42 passed, 3 red pre-existing sparse env (missing
watchfiles x2, radar-ingest rejections stash-proven same
red; `--noconftest` labelled, CI terminal decides);
ruff F,E9 clean (see journal).
Unverified: CI terminal, full conftest, resident old tree,
real radar scan/notify, Windows. Stock bad rows not
rewritten/deleted (Hughes approved deletion with
backup+list in CI-green round; not deleted in this line).
