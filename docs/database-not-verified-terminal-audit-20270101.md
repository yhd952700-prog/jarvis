# H database NOT_VERIFIED terminal audit (database-9f2f03c0be0e)

Terminal audit refresh 2027-01-02 PST (database-669c9855aba0) at
recovery-branch HEAD `e01f267ac` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: tantivy cold-build third pass
(database-6b7a49c9c0c1) closed VERIFIED QG-passed, code
`88e8a2a01` + `ba9a15f31`, terminal backfill `e01f267ac`,
session-scale runs `53321810507` success @`88e8a2a01` and
`53322501751` success @`ba9a15f31` re-verified via gh at this
refresh (SESSION_SCALE_EVIDENCE line read from the run log:
tantivy_build_ms 45937.4, was 50895.9 run `53321810507`,
-9.7% between the two code states on the same slow-runner
band, mount_warmup 1696.5ms, list_warmup 750.0ms,
bg_status=pending, chat_step_ms=None, search_mode
tantivy-bigram, search_total 500000, slow_count=0,
check_fail_count=0, steady p95 max 1035.2ms vs the unchanged
2000ms gate). Honest residual: both runners were uniformly
~1.6x slower than the 30344.1 baseline run
`53320641205` (mount_warmup 1109.3ms there), so an absolute
margin vs 30344.1 is NOT proven by these runs and is not
claimed; titles participant judgement remains the next
disclosed residual; no gate was lowered and no cost hidden.
Cross-version stays PINNED NOT_VERIFIED 0/4 (item 1,
re-verified: no `dist/`, 3 legacy tags, none is a 0.1.0
archive, GitHub Releases 0); whole-CI terminal still
OWED-BY-CI-WATCH (item 3, latest ci.yml queued `53321752707`
@`58e7f2b70`, prior runs cancelled, latest non-cancelled
terminal failure `53218272052`). No new NOT_VERIFIED debt
was opened by the tantivy third-pass work. Exactly two live
NOT_VERIFIED debts remain. Seven-debt repayment is not
claimed.

Terminal audit refresh 2027-01-02 PST (database-056fadbf829e) at
recovery-branch HEAD `0a56ecaf7` (= github
`recovery/ci-root-cause-20261231` tip, verified via gh branch
API). Since the previous refresh: list warmup cold margin
(database-0fdfe311e9cc) closed VERIFIED QG-passed, code
`a6cbde816`, terminal backfill `0a56ecaf7`, session-scale run
`53320641205` success @`a6cbde816` re-verified via gh at this
refresh (SESSION_SCALE_EVIDENCE line read from the run log:
list_warmup_ms 481.1, was 1929.1 run `53318820989`, -75%,
same bg_status=pending condition, chat_step_ms=None so the
cost was not moved into chat_step, mount_warmup 1109.3ms,
tantivy_build_ms 30344.1, search_mode tantivy-bigram,
search_total 500000, slow_count=0, check_fail_count=0,
steady p95 max 713.0ms vs the unchanged 2000ms gate).
Honest residual: titles participant judgement remains
disclosed; no gate was lowered and no cost hidden.
Cross-version stays PINNED NOT_VERIFIED 0/4 (item 1,
re-verified: no `dist/`, 3 legacy tags, none is a 0.1.0
archive, GitHub Releases 0); whole-CI terminal still
OWED-BY-CI-WATCH (item 3, latest ci.yml queued `53319502021`
@`db09f1dfb`, prior runs cancelled, latest non-cancelled
terminal failure `53218272052`). No new NOT_VERIFIED debt
was opened by the list warmup work. Exactly two live
NOT_VERIFIED debts remain. Seven-debt repayment is not
claimed.

Terminal audit refresh 2027-01-02 PST (database-8c50302a43cb) at
recovery-branch HEAD `5bb1dbb4d` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: tantivy cold-build second pass
(database-8290c5d42630) closed VERIFIED QG-passed, terminal
backfill `5bb1dbb4d`, session-scale run `53318820989` success
@`76f22b2ad` re-verified via gh at this refresh
(SESSION_SCALE_EVIDENCE: tantivy_build_ms 35496.1, was
144619.1 run `53317326507`, -75%, search_mode tantivy-bigram,
search_total 500000, mount_warmup 1052.5ms, list_warmup
1929.1ms disclosed with bg_status=pending that run,
slow_count=0, check_fail_count=0, steady p95 max 746.3ms vs
the unchanged 2000ms gate). Honest residual: 35496.1ms
remains a disclosed cold-build cost, no longer the dominant
term it was; list_warmup 1929.1ms that run is disclosed, not
hidden, and no gate was lowered. Cross-version stays PINNED
NOT_VERIFIED 0/4 (item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive, GitHub Releases 0);
whole-CI terminal still OWED-BY-CI-WATCH (item 3, latest
ci.yml queued `53319502021` @`db09f1dfb`, prior
`53317482584` cancelled, latest non-cancelled terminal
failure `53218272052`). No new NOT_VERIFIED debt was opened
by the tantivy second-pass work. Exactly two live
NOT_VERIFIED debts remain. Seven-debt repayment is not
claimed.

Terminal audit refresh 2027-01-02 PST (database-0a3dbce81c6f) at
recovery-branch HEAD `4f1571e35` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: tantivy cold-build
(database-be18809b773f) closed VERIFIED QG-passed, code
`18bbbb826`, terminal backfill `75e617032`, session-scale run
`53317326507` success @`18bbbb826` re-verified via gh at this
refresh (SESSION_SCALE_EVIDENCE line read from the run log:
tantivy_build_ms 144619.1, was 251122 run `53314108802`,
-42%, chat_step 291.3ms, list_warmup 419.9ms, mount_warmup
896.3ms, mount concurrency p95 672.2ms, slow_count=0,
check_fail_count=0, rows=500000). Honest residual:
144619.1ms is still the largest disclosed cold cost (one
identity judgement per doc remains); no gate lowered, no
cost hidden, production first search no longer pays it when
background warmup completes first. Cross-version stays
PINNED NOT_VERIFIED 0/4 (item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive, GitHub Releases 0,
workflow NOT-covered pin present); whole-CI terminal still
OWED-BY-CI-WATCH (item 3, latest ci.yml queued `53317482584`
@`f0b954942`, prior runs incl. `53314051193` cancelled,
latest non-cancelled terminal failure `53218272052`, 70-run
lookback zero success). No new NOT_VERIFIED debt was opened
by the tantivy cold-build work. Seven-debt repayment is not
claimed.

Tantivy cold-build terminal backfill 2027-01-02 PST
(database-be18809b773f, awaiting QG): session-scale run
`53317326507` success @`18bbbb826`, tantivy_build_ms
144619.1 (was 251122 run `53314108802`, -42%), search_mode
tantivy-bigram, search_total 500000, warmup_ms 218.9,
list_warmup 419.9ms, chat_step 291.3ms, mount_warmup
896.3ms, mount concurrency p95 672.2ms, slow_count=0,
check_fail_count=0. Root cause: per-doc identity judgement
ran twice on the identical doc_id==group_id seq string;
dedup halves judgement count with identical verdicts,
ensure runs single-flight off the store lock, and bounded
daemon warmup builds tantivy in background (persistence
reuse + incremental watermark unchanged). Honest residual:
144619.1ms is still the largest disclosed cold cost (one
judgement per doc remains); production first search no
longer pays it when warmup completes first, and the
session-scale prebuild still discloses it in full -- no
gate lowered, no cost hidden. Cross-version stays PINNED
NOT_VERIFIED 0/4; whole-CI terminal still
OWED-BY-CI-WATCH. Seven-debt repayment is not claimed.

Correction 2027-01-02 PST (QG rework of refresh at `4d1ef93b0`):
the cross-version evidence wording is corrected throughout this
doc -- 3 legacy tags (`workbench-visual-baseline-20261219`,
`v0.4.6-recovered`, `pre-zeroaccount-retire-20261217`, all
2026-12-31), none is a 0.1.0 archive and none provides the
0.1.0 dist archive; cross-version stays PINNED NOT_VERIFIED
0/4, unlock conditions unchanged, no archive invented.

Terminal audit refresh 2027-01-02 PST (database-5e6d062809e6) at
recovery-branch HEAD `ea485ee09` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: mount warmup second pass
(database-4414b21df1d4) closed VERIFIED QG-passed, code
`42cf1d55c` merged at `0829bb613`,
session-scale run `53314108802` success @`0829bb613`
re-verified via gh at this refresh (item 2b: mount_warmup
1369.8ms vs the unchanged 2000ms gate, chat_step 449.4ms,
list_warmup 689.1ms, mount concurrency p95 1170.0ms,
slow_count=0, check_fail_count=0). Honest disclosure:
mount_warmup 1369.8ms is higher than the previous run's
1167.4ms (run `53311418224`), and chat_step / list_warmup /
mount p95 all rose in the same run (352.0 -> 449.4ms,
492.9 -> 689.1ms, 971.0 -> 1170.0ms) -- the runner was
uniformly slower, so no mount improvement is claimed from
this run alone; the margin under the gate held and no cost
was moved. Cross-version stays PINNED NOT_VERIFIED 0/4
(item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub
Releases 0, workflow NOT-covered pin present); whole-CI
terminal still OWED-BY-CI-WATCH (item 3, latest ci.yml
queued `53314051193`, prior `53312100249` cancelled,
latest non-cancelled terminal failure `53218272052`). No
new NOT_VERIFIED debt was opened by the mount warmup
second pass. Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-371b78258d88) at
recovery-branch HEAD `b9888621f` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: chat step (database-8f41da3e0bf1)
closed VERIFIED QG-passed, session-scale run `53311418224`
success @`ff957419e` re-verified via gh at this refresh
(item 2b: double-low chat_step 352.0ms, list_warmup 492.9ms,
was 2160.3ms run `53309114087`, list_continuation=bg,
slow_count=0, check_fail_count=0, steady list p95 73.0ms,
mount concurrency p95 971.0ms); no disclosed cold step now
sits above the steady margins. Cross-version stays PINNED
NOT_VERIFIED 0/4 (item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0, workflow NOT-covered pin present);
whole-CI terminal still OWED-BY-CI-WATCH (item 3, latest
ci.yml queued `53312100249`, prior `53301436266` cancelled,
latest non-cancelled terminal failure `53218272052`). No new
NOT_VERIFIED debt was opened by the chat step work.
Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-8f41da3e0bf1
chat step QG rework, awaiting QG): chunked background list
prejudge continuation at `ff957419e` (four files named-add:
conversation_store/chat/main/cold-warmup guard; single-flight
daemon pre-judges remaining raw keys in 25-key chunks after
the bounded probe, capped 8000, full list semantics
unchanged). Session-scale run `53311418224` success
@`ff957419e`: double-low verified -- chat_step 352.0ms and
list_warmup 492.9ms (was 2160.3ms run `53309114087`, cost
no longer moved to first list), list_continuation=bg,
slow_count=0, check_fail_count=0, list p95 73.0ms, mount
concurrency p95 971.0ms. Local guard pytest OOM-killed
under host load, not counted; Actions terminal is the
evidence. Cross-version stays PINNED NOT_VERIFIED 0/4;
whole-CI terminal still OWED-BY-CI-WATCH. Seven-debt
repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-8f41da3e0bf1
chat step third pass, awaiting QG) at recovery-branch HEAD
`4b16e75ad` (= github `recovery/ci-root-cause-20261231` tip,
verified by ls-remote). Bounded list warmup probe
(probe_limit=50): session-scale run `53309114087` success
@`4b16e75ad`, chat_step 314.5ms (was 1941.2ms run
`53307722604`, probes 1745.3ms of it; now probes 89.9ms =
list_probe 81.7ms + mount_probe 8.3ms, imports 206.8ms,
store 216.5ms), slow_count=0, check_fail_count=0, steady
list p95 73.2ms, mount concurrency p95 922.1ms. Honest
disclosure: list_warmup_ms rose to 2160.3ms (was 541.9ms
run `53303764871`) -- the bounded probe no longer
pre-judges all 1000 persisted keys in background warmup,
so first-list judgement of remaining ids lands in
list_warmup; cost moved, not hidden, steady gates
unchanged and green. Full list semantics unchanged
(probe_limit only bounds warmup; garbage limit = full
list, guard test). Cross-version stays PINNED
NOT_VERIFIED 0/4; whole-CI terminal still
OWED-BY-CI-WATCH. Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-c096d6bc7b3a) at
recovery-branch HEAD `e66ea7efb` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: mount warmup
(database-3ad5ed52bcf7) closed VERIFIED QG-passed, run
`53303764871` success @`822398540` re-verified via gh at this
refresh (item 2b: mount_warmup 1277.2ms, was 1717.6ms,
chat_step 1847.3ms, was 2719.6ms, list_warmup 541.9ms, steady
mount p95 1118.3ms, slow_count=0, check_fail_count=0);
chat_step 1847.3ms is still the highest disclosed cold step,
seeded as pending database-8f41da3e0bf1 (session chat step
cold margin investigation), not a verified claim and not a
gate breach (warmup is not a steady p95 face). Cross-version
stays PINNED NOT_VERIFIED 0/4 (item 1, re-verified: no
`dist/`, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0, workflow
NOT-covered pin present); whole-CI terminal still
OWED-BY-CI-WATCH (item 3, refreshed run ids). No new
NOT_VERIFIED debt was opened by the mount warmup work.
Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-2b6ef481f739) at
recovery-branch HEAD `a0a389041` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: cold warmup margin
(database-93f7294584b1) closed VERIFIED QG-passed, run
`53301511118` success @`3712203ef` re-verified via gh at this
refresh (item 2b: list_warmup 826.4ms, was 2291.2ms,
slow_count=0, check_fail_count=0, steady list p95 87.8ms /
mount 1233.7ms); disclosed cold costs mount_warmup 1717.6ms
and chat warmup step 2719.6ms are seeded as pending
database-3ad5ed52bcf7 (session mount warmup cold margin
investigation), not a verified claim and not a gate breach
(warmup is not a steady p95 face). Cross-version stays PINNED
NOT_VERIFIED 0/4 (item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0, workflow NOT-covered pin present);
whole-CI terminal still OWED-BY-CI-WATCH (item 3, refreshed run
ids). No new NOT_VERIFIED debt was opened by the cold warmup
work. Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-d60128b9fa35) at
recovery-branch HEAD `8eb46ed4b` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: mount third pass
(database-a05b79bc5eea) closed VERIFIED QG-passed, run
`53298313188` success @`42bdb26e0` re-verified via gh at this
refresh (item 2b: mount concurrency p95 1266.7ms, was 1732.4ms,
slow_count=0, check_fail_count=0, steady p95 all <1300ms);
cold list_warmup 2291.2ms in that run is disclosed, seeded as
pending database-93f7294584b1 (session cold warmup margin
investigation), not a verified claim and not a gate breach
(warmup is not a steady p95 face). Cross-version stays PINNED
NOT_VERIFIED 0/4 (item 1, re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0, workflow NOT-covered pin present);
whole-CI terminal still OWED-BY-CI-WATCH (item 3, refreshed run
ids). No new NOT_VERIFIED debt was opened by the mount work.
Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-a8f192607a54) at
recovery-branch HEAD `2ddeca4f6` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: search index deep-pagination p95
margin (database-724eb762db06) closed VERIFIED QG-passed, run
`53294935773` success @`d59819954` re-verified via gh at this
refresh (item 2b: index deep p95 239.5ms, single-char degrade
289.4ms, slow_count=0); mount concurrency p95 1732.4ms in that
run is again the thinnest margin vs the 2000ms gate, seeded as
pending database-a05b79bc5eea (mount third pass), not a verified
claim. Cross-version stays PINNED NOT_VERIFIED 0/4 (item 1,
re-verified: no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0,
workflow NOT-covered pin present); whole-CI terminal still
OWED-BY-CI-WATCH (item 3, refreshed run ids). No new
NOT_VERIFIED debt was opened by the deep-pagination work.
Seven-debt repayment is not claimed.

Terminal audit refresh 2027-01-02 PST (database-bf9850605a5f) at
recovery-branch HEAD `4803797d6` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the previous refresh: single-char degrade
(database-bf299929edce), deep-offset/merged-owner
(database-93dee95f89a3) and mount second pass
(database-530a717b55e5) closed VERIFIED, each QG-passed with
Actions evidence re-verified via gh at this refresh (item 2b);
cross-version stays PINNED NOT_VERIFIED 0/4 (item 1, re-verified:
no `dist/`,
3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0, workflow NOT-covered
pin present); whole-CI terminal still OWED-BY-CI-WATCH (item 3,
refreshed run ids). No new NOT_VERIFIED debt was opened by the
margin work; seeded next task database-724eb762db06 (search index
deep-pagination p95 margin) is pending work, not a verified
claim. Seven-debt repayment is not claimed.

Re-audit refresh 2027-01-02 PST (database-1bcb0b4bb457) at
recovery-branch HEAD `4d120cc9e` (= github
`recovery/ci-root-cause-20261231` tip, verified by ls-remote).
Since the original audit: operator batches 1-3 and PG concurrency
closed VERIFIED (items 2/4 below, unchanged evidence), session
mount/list p95 margin faces closed VERIFIED (new item 2b),
cross-version unlock rechecked 0/4 and stays PINNED (item 1),
whole-CI terminal still OWED-BY-CI-WATCH (item 3, refreshed run
ids). No new NOT_VERIFIED debt was opened by the p95 work.
Seven-debt repayment is not claimed.

Audited 2027-01-01 PST at recovery-branch HEAD `f255b1ef5`
(`recovery/ci-root-cause-20261231`). Sources: scheduler store
`.jarvis-autonomous/tasks.db` database-route evidence/review fields
(31 done + this task), repo guards/runbook, GitHub Actions run list
via `gh`. Every remaining NOT_VERIFIED item gets exactly one
disposition: VERIFIED (evidence run id), PINNED (blocker + unlock
conditions + guard), or OWED-BY-CI-WATCH (whole-CI terminal, not a
database-local claim). No item is silently dropped; the guard
`tests/test_h_not_verified_terminal_audit.py` fails if an item id or
its disposition marker disappears from this file.

## 1. cross-version backup restore — PINNED NOT_VERIFIED

- Item: `scripts/acceptance/backup_cross_version_e2e.py` needs the
  real 0.1.0 dist archive
  `dist/installer/_archive/20261107-mixed-0.1.0-and-0.1.1/jarvis-0.1.0.zip`.
- Re-checked this audit: no `dist/` in tree, 3 legacy tags only
  `pre-zeroaccount-retire-20261217`, `v0.4.6-recovered`,
  `workbench-visual-baseline-20261219` (all 2026-12-31),
  none is a 0.1.0 archive, GitHub Releases empty.
  Second blocker unchanged: stage-1 `seed()` contract is stale
  (real 0.1.0 gateway has register/login, no local-session).
- Unlock conditions (all four, from
  `docs/backup-restore-runbook.md` cross-version section): archive
  lands at pinned path with source+sha256 recorded and merge-gate
  passed; stage-1 contract re-aimed to 0.1.0 and truly run;
  workflow wiring push+PR with `CROSS_VERSION_HASH_EVIDENCE` line;
  same batch removes the NOT_VERIFIED pin and records the Actions
  run id.
- Guard: `test_cross_version_pinned_disposition` in
  `tests/test_backup_restore_e2e_workflow_guard.py` (all-or-nothing:
  partial re-attach fails).
- Unlock recheck 2027-01-02 (database-5cfe6e0de1a1, commit
  `9a2b6b136`, QG PASS): 0/4 conditions met — archive absent
  locally and in git history, 3 legacy tags, none is a 0.1.0 archive, +
  GitHub Releases 0 for 0.1.0, stage-1 seed contract still
  stale at both ends,
  workflow still unwired (NOT covered only), pin present; script
  true-run fails closed rc=1. Re-verified at this refresh: no
  `dist/` in tree. Disposition renewed: PINNED NOT_VERIFIED,
  unlock conditions unchanged.
- Re-verified 2027-01-02 (database-bf9850605a5f): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
  GitHub Releases 0, backup-restore-e2e workflow still carries
  the NOT-covered NOT_VERIFIED pin for this face, script present
  but unwired. Disposition renewed again: PINNED NOT_VERIFIED,
  unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-a8f192607a54): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
  GitHub Releases 0 (`gh release list` empty), backup-restore-e2e
  workflow still carries the NOT-covered NOT_VERIFIED pin,
  `scripts/acceptance/backup_cross_version_e2e.py` present but
  unwired. Disposition renewed again: PINNED NOT_VERIFIED,
  unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-d60128b9fa35): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-2b6ef481f739): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-c096d6bc7b3a): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-371b78258d88): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-5e6d062809e6): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-0a3dbce81c6f): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-056fadbf829e): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.
- Re-verified 2027-01-02 (database-669c9855aba0): still 0/4 —
  no `dist/` in tree, 3 legacy tags, none is a 0.1.0 archive,
GitHub Releases 0 (`gh release list` empty),
  backup-restore-e2e workflow still carries the NOT-covered
  NOT_VERIFIED pin, `scripts/acceptance/backup_cross_version_e2e.py`
  present but unwired. Disposition renewed again: PINNED
  NOT_VERIFIED, unlock conditions unchanged, no archive invented.

## 2. Full script e2e (census batches 1-8) — SPLIT disposition

Covered by Actions true runs since the batch notes were written:

- backup acceptance trio + ops drill + alembic matrix + CLI restore
  + scale bench: `backup-restore-e2e` run `53229308767` success
  @`157db30e0` (SCALE_BENCH / CLI_RESTORE evidence lines).
- session scale (1000 sessions / 500k rows):
  `session-scale-baseline` run `53244288898` success @`8e3a0e17b`,
  slow_count=0.
- verify_metrics_persist on real Postgres: CI P0 ephemeral-DB job
  (postgres:16 service, alembic head + metrics write/read) plus
  `verify_metrics_persist.yml`; PG dual-track run `53103858695`
  success (database-55676139).

Operator scripts batch 1 (database-f93d236e8785, 2027-01-01):
six of the ten pinned scripts now have a real Actions face in
`.github/workflows/operator-scripts-e2e.yml`, each step asserting
its evidence line (guard
`tests/test_operator_scripts_e2e_workflow_guard.py`):

- `bench_audit_chain --quick` (BENCH_AUDIT_CHAIN_EVIDENCE,
  verified_rows=500 asserted),
- `forensics_evidence_store_pollution` on a seeded synthetic
  store (FORENSICS_EVIDENCE; absent-store NOT FOUND empty run
  rejected in-step, store sha256 byte-identical after),
- `log_leak_scan --self-test` negative control + seeded clean
  scan (LOG_LEAK_SCAN_EVIDENCE),
- `upgrade_drill` alembic 006 -> head -> downgrade -> failure
  rollback (UPGRADE_DRILL_EVIDENCE, all checks PASS asserted),
- `audit_chain_key_e2e` re-aimed from deleted register/login to
  loopback local-session owner contract, login-event check now
  action=local_session/target=owner (AUDIT_CHAIN_KEY_EVIDENCE),
- `lifespan_live_smoke` real gateway mounts + headless
  desktop/mobile zero-pageerror via playwright chromium in the
  project venv, JARVIS_SMOKE_HEADLESS_PYTHON override, missing
  interpreter still fails (LIFESPAN_SMOKE_EVIDENCE).

VERIFIED 2027-01-01 (database-f93d236e8785): run `53247523557`
success @`08b1f64b2`, all six steps green with evidence lines
BENCH_AUDIT_CHAIN_EVIDENCE rows=500 verified_rows=500
bytes_per_row=671.74, FORENSICS_EVIDENCE events=12 principals=3
store sha256 unchanged, LOG_LEAK_SCAN_EVIDENCE self_test=PASS
clean_hits=0, UPGRADE_DRILL_EVIDENCE checks=20/20,
AUDIT_CHAIN_KEY_EVIDENCE checks=49 failed=0,
LIFESPAN_SMOKE_EVIDENCE passed=23 total=23 (headless
desktop1440/mobile390 zero pageerrors).

Operator scripts batch 2 (database-28b0e31a6d0d, 2027-01-01):
two more scripts re-aimed and wired into the same workflow,
each step asserting its evidence line (guard extended same
batch). VERIFIED 2027-01-01: run `53253584929` success
@`efec16236`, all eight steps green incl. audit traceability
39/39 (target field populated after the projection-truncation
fix: identity keys survive the 20-key cap, run `53252472888`
root cause) and usage ledger reconciliation:

- `audit_traceability_e2e` re-aimed from the deleted
  multi-account tree to loopback local-session owner/employee
  scope (hire/assign/delete/export traceability, boundary,
  tamper detection, 200-op retention; register/login asserted
  404) -- AUDIT_TRACEABILITY_EVIDENCE.
- `usage_ledger_reconciliation` re-aimed to owner contract +
  in-process stub provider on the Ollama wire shape with
  deterministic provider usage (11/7 tokens, estimated=0;
  timeout/401/429/budget/foreign-key rounds add no rows;
  ledger-audit correlation join) -- USAGE_LEDGER_EVIDENCE.
  This is explicitly NOT a real Ollama `qwen2.5:3b` model
  claim; a real-model run remains a local-machine check.

Operator scripts batch 3 (database-ce278eaeecfd, 2027-01-01):
the last two pinned scripts get their honest faces -- neither
is a Linux-partial or CI-overlay claim:

- `local_attack_surface_e2e` re-aimed to the local-session
  owner contract (deleted register/login/recovery-rotate
  asserted 404; recovery code issued via kernel
  `rotate_recovery_code` in a subprocess carrying the isolated
  instance env, then DACL named-pipe handoff) and wired as a
  `windows-2022` job in the same workflow: pipe DACL readback
  (protected, only current-user SID), restricted-token denial
  with Users-pipe negative control, seeded private files
  tightened by the product ACL authority then DACL-read-back
  (proves checker+tighten on a windows runner; does NOT claim
  an installer produced them -- installer face stays
  windows-installer / real-machine), backup-no-secrets,
  uninstall residue, key-egress cases. Negative controls must
  exit 1 with 0/4 (LOCAL_ATTACK_NEGATIVE_CONTROL_EVIDENCE);
  the main evidence line is Windows-gated in the script, and
  the workflow fails on any [SKIP]. Release-lock exact copy
  synced same batch (restamp seq8, changed=1).
  VERIFIED 2027-01-01: run `53270172302` @`dd2c886f3`,
  local-attack-surface-windows job success (negative controls
  exit 1 0/4, main checks 85/85, no [SKIP],
  LOCAL_ATTACK_SURFACE_EVIDENCE failed=0
  contract=local-session-owner windows=True
  allow_missing_installed=False). Path there, root-caused:
  run `53263890531` 75/81 (audit bool facts
  key_reentered/stored_key_resent masked to [redacted] --
  fixed exact-bool keep in audit_value; installer orphan-sweep
  spec stale; seed used windows_acl.tighten SetFileSecurity
  which does not set SE_DACL_PROTECTED), run `53269057195`
  78/85 (orphan-sweep needle paren; PowerShell Get-Acl reader
  returned protected=False/aces=[] despite seed
  is_restricted assert -- replaced with win32 GetFileSecurity
  readback, ACE non-empty/contains-me anti-vacuous check).
  A Linux partial run is still not evidence.
- `measure_coldstart_fsync` recorded run on the target
  filesystem (not CI): script now reads the work-dir mount
  from /proc/mounts (stacked mounts: later entry wins --
  this host stacks btrfs /home/hatch over an overlay entry),
  refuses tmpfs/overlay/ramfs/unknown work dirs exit 2
  (negative control: /tmp tmpfs refused), and exits nonzero
  if audit verify fails or any coldstart never reaches
  /v1/ready. Recorded 2027-01-01 on this host, work dir
  ~/workspace/jarvis-coldstart-recorded-20270101/recorded-batch3
  (btrfs + user quota, same filesystem class as the real data
  dir), defaults audit-n=100, fresh 3 + existing 3, base HEAD
  `1de02653c`, script blob `e3e8257eb`, loadavg ~0.9-1.5.
  Interpreter was an existing project venv read-only
  (baseline tree has no .venv; tools-venv lacks cachetools
  and its gateway attempt failed exit 1 -- environment, not
  script); local Node 24.22.1, not the pinned 24.24.0.
  COLDSTART_FSYNC_EVIDENCE filesystem=btrfs
  target_filesystem=True audit_n=100 verify_ok=True
  verify_count=200 single_p50_ms=51.72 single_p95_ms=79.27
  bare_fsync_p50_ms=15.45 coldstart_runs=6
  ready_median_s=26.44 ready_max_s=29.48. Detail: pragmas
  journal=delete synchronous=FULL(2); concurrent 100 appends
  wall 1.05s, errors none, per-call p50 145.82ms; raw matrix
  p50 DELETE/FULL 50.70, DELETE/NORMAL 32.86, PERSIST/FULL
  48.63, TRUNCATE/FULL 62.39 ms; ready fresh 29.48/27.01/
  28.12s, existing 25.74/25.86/25.88s. These are this-host
  recorded numbers under load, not a capacity guarantee and
  not a CI claim. VERIFIED as recorded-run face.

Raw-ceiling / never-imports-src / cross-tree bare connects inside
them stay terminal dispositions (census batch9, 13 calls), not
migration debt. Migrated connection faces remain regression-
pinned in `tests/test_h_bare_connect_fk_audit.py`.

## 2b. Session mount/list p95 margin faces — VERIFIED (refresh)

Gate unchanged 2000ms, no rerun-as-fix; each QG-passed:

- Mount concurrency (database-7cc438cf229b): session-scale runs
  `53273163890` mount p95 1328ms and `53275084410` @`df272e056`
  mount p95 1595ms, slow_count=0. Honest residual recorded then:
  run `53274092610` failed mount 2979ms on a uniformly ~1.7x
  slow runner — runner variance could still breach.
- List first-screen (database-e86ada291c35): run `53278092635`
  success @`36fc0089d`, list p95 1371->559ms, page2 p95 869ms,
  slow_count=0.
- Mount residual (database-b8d47f4973ec): run `53280147207`
  success @`a7d05b55c` (re-verified via gh at this refresh),
  mount p95 920.7ms (was 1906.7ms), p50 795.6ms, slow_count=0,
  check_fail_count=0, rows=500000. The slow-runner residual is
  narrowed, not declared impossible; no capacity guarantee.
- Single-char degrade (database-bf299929edce): run `53281649418`
  success @`c460e983c` (re-verified via gh at refresh
  database-bf9850605a5f), single-char scan p95 836.3->677.5ms,
  mount p95 885.8ms, list p95 542.3ms, slow_count=0,
  check_fail_count=0, degraded notice intact.
- Deep-offset / merged-owner (database-93dee95f89a3): run
  `53287164377` success @`9b41293a2`, deep-scan-offset60000 p95
  1191.5ms, deep-index-offset10000 p95 1240.2ms, slow_count=0,
  check_fail_count=0. Honest residual recorded then: mount p95
  1916.4ms in that run was thin vs the 2000ms gate, which seeded
  the second pass below.
- Mount second pass (database-530a717b55e5): run `53290491133`
  success @`afa1416ea`, mount p95 1314.2ms (was 1916.4ms),
  slow_count=0, check_fail_count=0. Same run recorded index
  deep-pagination p95 856.6ms and single-char degrade 789.7ms;
  that margin is seeded as pending database-724eb762db06, not
  claimed further here. Runner variance is narrowed, never
  declared impossible; no capacity guarantee.
- Search index deep-pagination (database-724eb762db06): run
  `53294935773` success @`d59819954` (re-verified via gh at
  refresh database-a8f192607a54, SESSION_SCALE_EVIDENCE line
  read from the run log), index deep-pagination
  (offset=10000) p95 239.5ms (was 856.6ms), single-char
  degrade p95 289.4ms (was 789.7ms), single-char deep
  (offset=60000) p95 357.3ms, list p95 475.2/700.9ms,
  slow_count=0, check_fail_count=0, rows=500000. Honest
  residual: mount concurrency p95 1732.4ms in that run is
  again the thinnest margin vs the 2000ms gate; seeded as
  pending database-a05b79bc5eea (mount third pass), not
  claimed further here. Runner variance is narrowed, never
  declared impossible; no capacity guarantee.
- Mount third pass (database-a05b79bc5eea): run `53298313188`
  success @`42bdb26e0` (re-verified via gh at refresh
  database-d60128b9fa35, SESSION_SCALE_EVIDENCE line read from
  the run log), mount concurrency p95 1266.7ms (was 1732.4ms),
  slow_count=0, check_fail_count=0, rows=500000, steady p95
  all <1300ms (list 105.4/103.6ms, index deep-pagination
  196.3ms, single-char degrade 243.5ms, single-char deep
  340.0ms). Honest residual: cold list_warmup 2291.2ms and
  mount_warmup 1311.8ms in that run; warmup is disclosed, not
  a steady-state p95 face, seeded as pending
  database-93f7294584b1 (session cold warmup margin
  investigation), not claimed further here. Runner variance
  is narrowed, never declared impossible; no capacity
  guarantee.
- Cold warmup margin (database-93f7294584b1): root cause of
  cold list_warmup 2291.2ms (run `53298313188`, steady list
  p95 105.4ms) was first-request store construction, not
  list SQL: canonicalize ran a DISTINCT scan over all 500k
  owner-index entries, chat-session backfill ran a GROUP BY
  over all 500k turns even when every entity existed, and
  chat.warmup() only imported the store module (construction
  happened only with search-index warmup on), so the cold
  cost landed on the first user-facing list; title-key
  resolution also paid one has_rows seek per page session.
  Fix landed this batch: skip-scan distinct, missing-only
  backfill (exact row semantics, guard-pinned), warmup
  constructs the store singleton even with index warmup
  off, bulk has_rows (VALUES+EXISTS). Local component:
  restart-shape construction 391ms -> 9.3ms on the seeded
  500k-row library, bulk probe 0.79ms -> 0.09ms per page;
  guard tests/test_session_cold_warmup_guard.py 5 passed.
  First Actions run `53300398624` success @`d4dc517b6`
  (slow_count=0, steady list p95 70.7ms) honestly showed
  cold list_warmup still 2344.7ms: construction was not
  the whole cold path. Attribution disclosure added
  (bg_before_list from /v1/startup) plus a warmup
  list-path probe (store.list_session_ids once after
  construction, best-effort). Run `53301511118` success
  @`3712203ef`: list_warmup 826.4ms (was 2291.2ms),
  bg_status=done, chat warmup step 2719.6ms in the
  background, mount_warmup 1717.6ms disclosed, steady
  p95 list 87.8ms / mount 1233.7ms, slow_count=0,
  check_fail_count=0, rows=500000. Cold first list now
  carries margin under the unchanged 2000ms steady gate;
  no rerun-as-fix (each run followed a code change).
  Closed VERIFIED QG-passed (re-verified via gh at refresh
  database-2b6ef481f739: run `53301511118` completed success
  @`3712203ef`, list_warmup 826.4ms, slow_count=0). Honest
  residual: mount_warmup 1717.6ms and chat warmup step
  2719.6ms disclosed in that run; seeded as pending
  database-3ad5ed52bcf7 (session mount warmup cold margin
  investigation), not claimed further here. Runner variance
  is narrowed, never declared impossible; no capacity
  guarantee. Seven-debt repayment is not claimed.
- Mount warmup margin (database-3ad5ed52bcf7): root causes on
  the cold mount path were (1) first history read of each
  mount session re-registered a chat_sessions entity the
  backfill already created, paying dirty-page upsert + FULL
  commit under the store lock for an updated_at bump alone;
  a re-register that changes no field under the ON CONFLICT
  rules is now a true no-op (no INSERT, trace-pinned), while
  fills/title/agent/space changes still write, Space mismatch
  still fails closed first, and append paths keep
  skip_noop=False; (2) frontend mount reads page_size pages,
  a face limit/offset history never exercises, so its first
  use landed inside the first concurrent mount; chat.warmup
  now probes an empty-key page_size=1 page best-effort (no
  real session read, no row written, guard-pinned). Gate
  unchanged 2000ms, no rerun-as-fix. Run `53303764871`
  success @`822398540` (re-verified via gh at refresh
  database-c096d6bc7b3a, SESSION_SCALE_EVIDENCE line read
  from the run log): mount_warmup 1277.2ms (was 1717.6ms),
  chat_step 1847.3ms (was 2719.6ms), list_warmup 541.9ms,
  steady mount p95 1118.3ms, steady p95 all <1200ms,
  slow_count=0, check_fail_count=0, rows=500000. Closed
  VERIFIED QG-passed. Honest residual: chat_step 1847.3ms
  is still the highest disclosed cold step; seeded as
  pending database-8f41da3e0bf1 (session chat step cold
  margin investigation), not claimed further here. Runner
  variance is narrowed, never declared impossible; no
  capacity guarantee. Seven-debt repayment is not claimed.
- Chat step (database-8f41da3e0bf1): bounded list warmup
  probe first cut chat_step 1847.3ms to 314.5ms (run
  `53309114087` success) but honestly moved first-list
  judgement of the remaining persisted keys into
  list_warmup 2160.3ms; chunked background list prejudge
  continuation (single-flight daemon, 25-key chunks,
  capped 8000, full list semantics unchanged) then closed
  both: run `53311418224` success @`ff957419e`
  (re-verified via gh at refresh database-371b78258d88),
  double-low chat_step 352.0ms and list_warmup 492.9ms,
  list_continuation=bg, steady list p95 73.0ms, mount
  concurrency p95 971.0ms, slow_count=0,
  check_fail_count=0, rows=500000. Closed VERIFIED
  QG-passed; terminal backfill `a9a05191b`. No disclosed
  cold step now sits above the steady margins; runner
  variance is narrowed, never declared impossible; no
  capacity guarantee. Seven-debt repayment is not claimed.
- Mount warmup second pass (database-4414b21df1d4): skip
  unusable bot-space resolve (only fills a NULL binding;
  jarvis agent is None by definition, a bound row keeps its
  space) plus light register/touch faces (gateway discards
  those rows yet paid judged re-reads around the same
  upsert/UPDATE x20 first mount reads); mismatch/ended/
  fill semantics and synchronous activity persist kept,
  stub fallback kept, code `42cf1d55c` merged at
  `0829bb613`. Run `53314108802` success @`0829bb613`
  (re-verified via gh at refresh database-5e6d062809e6,
  SESSION_SCALE_EVIDENCE line read from the run log):
  mount_warmup 1369.8ms vs the unchanged 2000ms gate,
  chat_step 449.4ms, list_warmup 689.1ms, mount
  concurrency p95 1170.0ms, steady list p95 83.0/94.3ms,
  slow_count=0, check_fail_count=0, rows=500000. Honest
  disclosure: mount_warmup rose from 1167.4ms (run
  `53311418224`) and every other disclosed step rose with
  it (chat_step 352.0 -> 449.4ms, list_warmup 492.9 ->
  689.1ms, mount p95 971.0 -> 1170.0ms) -- a uniformly
  slower runner, so this run proves margin held under a
  slow runner, not a mount improvement; no cost moved, no
  rerun-as-fix. Runner variance is narrowed, never
  declared impossible; no capacity guarantee. Seven-debt
  repayment is not claimed.
- Tantivy cold-build (database-be18809b773f): per-doc
  identity judgement ran twice on the identical
  doc_id==group_id seq string, and background warmup built
  only FTS5 so the cold rebuild landed synchronously on
  first search under the store lock; dedup of the identical
  judgement (identical verdicts, secret-shaped ids still
  refused), single-flight ensure off the store lock, and
  bounded daemon tantivy warmup landed at `18bbbb826`
  (persistence reuse + incremental watermark unchanged,
  gate unchanged). Run `53317326507` success @`18bbbb826`
  (re-verified via gh at refresh database-0a3dbce81c6f,
  SESSION_SCALE_EVIDENCE line read from the run log):
  tantivy_build_ms 144619.1 (was 251122 run `53314108802`,
  -42%), chat_step 291.3ms, list_warmup 419.9ms,
  mount_warmup 896.3ms, mount concurrency p95 672.2ms,
  slow_count=0, check_fail_count=0, rows=500000. Closed
  VERIFIED QG-passed; terminal backfill `75e617032`.
  Honest residual: 144619.1ms is still the largest
  disclosed cold cost, disclosed in full by the
  session-scale prebuild; no cost hidden, no rerun-as-fix.
  Runner variance is narrowed, never declared impossible;
  no capacity guarantee. Seven-debt repayment is not
  claimed.

## 3. Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED

Database batches repeatedly recorded "CI terminal owed". Terminal
state at original audit (`gh run list --workflow ci.yml`,
recovery branch): latest run `53244287742` @`8e3a0e17b`
in_progress; latest completed terminal failure `53218272052`
@`59d14c24f`. Refreshed 2027-01-02 (database-1bcb0b4bb457):
latest ci.yml run `53279797065` @`90a41e1ed` queued, the seven
before it cancelled by successor pushes, latest completed
non-cancelled terminal still failure `53218272052` @`59d14c24f`.
Refreshed again 2027-01-02 (database-bf9850605a5f): latest
ci.yml run `53290097041` @`962790a2f` in_progress, the runs
before it cancelled by successor pushes, latest completed
non-cancelled terminal still failure `53218272052` @`59d14c24f`
(60-run lookback). Refreshed again 2027-01-02
(database-a8f192607a54): latest ci.yml run `53293046757`
@`e80a74ac1` in_progress, the runs before it (incl.
`53290097041`) cancelled by successor pushes, latest completed
non-cancelled terminal still failure `53218272052` @`59d14c24f`
(80-run lookback, next four also failure). Refreshed again
2027-01-02 (database-d60128b9fa35): latest ci.yml run
`53296632604` @`0dd044887` in_progress, the runs before it
(incl. `53293046757`, now cancelled) cancelled by successor
pushes, latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f` (58-run lookback, next five also
failure). Refreshed again 2027-01-02
(database-2b6ef481f739): latest ci.yml run `53301436266`
@`81aac851c` queued, the runs before it (incl.
`53299415018` and `53296632604`, now cancelled) cancelled by
successor pushes, latest completed non-cancelled terminal
still failure `53218272052` @`59d14c24f` (60-run lookback,
next five also failure, zero success). Refreshed again 2027-01-02
(database-c096d6bc7b3a): latest ci.yml run `53301436266`
@`81aac851c` now in_progress (was queued), the runs before it
cancelled by successor pushes, latest completed non-cancelled
terminal still failure `53218272052` @`59d14c24f` (80-run
lookback, next two also failure, zero success). Refreshed again
2027-01-02 (database-371b78258d88): latest ci.yml run
`53312100249` @`25a362eaa` queued, the runs before it (incl.
`53301436266`, now cancelled) cancelled by successor pushes,
latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f` (65-run lookback, next five also
failure, zero success). Refreshed again 2027-01-02
(database-5e6d062809e6): latest ci.yml run `53314051193`
@`b9fc9fc73` queued, the runs before it (incl.
`53312100249`, now cancelled) cancelled by successor pushes,
latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f` (80-run lookback, next five also
failure, zero success). Refreshed again 2027-01-02
(database-0a3dbce81c6f): latest ci.yml run `53317482584`
@`f0b954942` queued, the runs before it (incl.
`53314051193`, now cancelled) cancelled by successor pushes,
latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f` (70-run lookback, next five also
failure, zero success). Refreshed again 2027-01-02
(database-056fadbf829e): latest ci.yml run `53319502021`
@`db09f1dfb` still queued, the runs before it (incl.
`53317482584`, now cancelled) cancelled by successor pushes,
latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f`. Refreshed again 2027-01-02
(database-669c9855aba0): latest ci.yml run `53321752707`
@`58e7f2b70` queued, the runs before it (incl.
`53319502021`, now cancelled) cancelled by successor pushes,
latest completed non-cancelled terminal still failure
`53218272052` @`59d14c24f` (80-run lookback, zero success).
No completed
ci.yml success exists for any recent HEAD, so the whole-CI
terminal for current HEAD is NOT_VERIFIED and must not be claimed
green by the database route. Owner is the ci route / ci-watch
single instance; database guards enter CI collection like every
other test, and their local `--noconftest` passes (host-OOM
workaround, item 5) are not a CI substitute. Unlock: a completed
`ci.yml` run at a named SHA with conclusion success, recorded by
ci-watch; database then re-pins this section with that run id.

## 4. Postgres items — VERIFIED

- Dual-track verification: run `53103858695` success, alembic 011
  head, 73 tables, 13 CASCADE FKs (database-55676139).
- PG concurrency under the concurrent-write drill: VERIFIED
  2027-01-01 (database-d3b3ac4fc9fa). scripts/
  pg_concurrent_write_drill.py runs the same 6x50 hash-set drill
  as the SQLite face (database-93ee37a67ef8) against the CI
  PostgreSQL service in verify_metrics_persist.yml (dispatch) and
  ci.yml P0 Gate, fails closed on non-PG URLs, guard
  tests/test_h_pg_concurrent_write_drill.py same batch. Evidence:
  run `53246896700` success @`a6d43c4f2`, PG_DRILL_EVIDENCE
  postgresql 16.16, rows 300, per-space 100/100/100, fk_rejected
  6, race_winners 1, hash_set_equal true, rowset_sha256
  682065cda341b49e11c48a3dcd2f494cf71e92856f21babb25128a90ea3ecbbc
  (identical to the SQLite drill rowset). First dispatch run
  `53246757693` failed: ON CONFLICT arbiter index does not cover
  the PK, race loser raised UniqueViolation; fixed to bare
  ON CONFLICT DO NOTHING, guard pin updated same batch.

## 5. Local pytest host-OOM NOT_VERIFIED notes — SUPERSEDED, scoped

Several batches recorded "pytest local NOT_VERIFIED (conftest OOM
on 1.5-core host)" and proved guards via `--noconftest` /
direct-run. That remains the honest local method for guard files;
it is superseded as a coverage claim only where Actions faces
above truly run the same code. It does not upgrade item 3.

## 6. Smaller carried items — disposition each

- knowledge-converge fixture (database-ac7affb01753):
  NOT_VERIFIED locally (conftest OOM); covered only when CI
  collection runs it — same unlock as item 3, PINNED to CI
  terminal.
- old-data compatibility shapes (database-14405948): guard 4
  passed + prior 17 passed; the alembic-missing local skip is
  superseded by Actions alembic matrix in backup-restore-e2e
  (item 2). VERIFIED via that face; shapes guard stays.
- CLI full-manager local NOT_VERIFIED (database-164e1338ac8c):
  VERIFIED on Actions (dual-engine run `53164180312` success,
  CLI restore evidence in run `53229308767`).
- Acceptance migration/routes-diff stale contract
  (database-7074d72ee0a9): VERIFIED after re-aim, run
  `53199238776` success @`aeead2ca0`.
- ORM drift / autogenerate zero-ops (database-8021434b41bb):
  direct-run guards 8/8 with negative controls; pytest-in-CI part
  folds into item 3. PINNED to CI terminal for the collection
  claim only.

## Remaining after this audit

Exactly two live NOT_VERIFIED debts, each with owner + unlock
(re-confirmed at 2027-01-02 refresh database-0a3dbce81c6f):
cross-version archive face (item 1, 0/4, needs a real 0.1.0
archive nobody has) and whole-CI terminal +
knowledge-converge collection (items 3/6, ci-watch / Actions,
latest ci.yml queued `53317482584`, latest non-cancelled
terminal failure `53218272052`). Session mount/list/search p95
faces item 2b VERIFIED incl. runs `53281649418`, `53287164377`,
`53290491133`, `53294935773` (deep p95 239.5ms),
`53298313188` (mount third p95 1266.7ms, slow_count=0),
`53301511118` (cold list_warmup 826.4ms, slow_count=0),
`53303764871` (mount_warmup 1277.2ms, chat_step 1847.3ms,
steady mount p95 1118.3ms, slow_count=0),
`53311418224` (chat_step 352.0ms, list_warmup 492.9ms
double-low, slow_count=0),
`53314108802` (mount_warmup 1369.8ms vs 2000ms gate,
higher than prior 1167.4ms on a uniformly slower runner,
chat_step 449.4ms, list_warmup 689.1ms, slow_count=0);
`53317326507` (tantivy_build_ms 144619.1, was 251122,
mount_warmup 896.3ms, chat_step 291.3ms, list_warmup
419.9ms, slow_count=0, QG-passed);
database-be18809b773f tantivy cold-build now closed VERIFIED
(QG-passed, run `53317326507`, residual 144619.1ms still
largest disclosed cold cost);
database-3ad5ed52bcf7 pending work is now closed VERIFIED
(session mount warmup cold margin, QG-passed);
database-8f41da3e0bf1 pending work is now closed VERIFIED
(session chat step cold margin, QG-passed, double-low
run `53311418224`);
database-4414b21df1d4 pending work is now closed VERIFIED
(session mount warmup second pass, QG-passed,
run `53314108802`).
Operator scripts:
six batch-1 faces VERIFIED run `53247523557`, two batch-2
faces VERIFIED run `53253584929`, batch-3
measure_coldstart_fsync VERIFIED as target-filesystem recorded
run above, local_attack_surface_e2e windows face VERIFIED run
`53270172302`. All ten operator scripts now have a true face.
PG concurrency (item 4) closed by run `53246896700` above.
Seven-debt repayment is not claimed.

Tantivy cold-build second pass (database-8290c5d42630,
awaiting QG): run `53318820989` success @76f22b2ad,
SESSION_SCALE_EVIDENCE tantivy_build_ms=35496.1, was
144619.1 run `53317326507` (-75%), search_mode=tantivy-bigram
search_total=500000, mount_warmup 1052.5ms, list_warmup
1929.1ms disclosed (bg_status=pending that run), slow_count=0,
check_fail_count=0, steady p95 max 746.3ms vs 2000ms gate.
Residual 35496.1ms remains a disclosed cold-build cost, no
longer the dominant term it was; cross-version 0/4 PINNED and
whole-CI owed unchanged. Seven-debt repayment is not claimed.
database-8290c5d42630 tantivy cold-build second pass now
closed VERIFIED (QG-passed, run `53318820989`, residual
35496.1ms disclosed, list_warmup 1929.1ms bg pending
disclosed, slow_count=0).

List warmup cold margin (database-0fdfe311e9cc, awaiting
QG): run `53320641205` success @a6cbde816,
SESSION_SCALE_EVIDENCE list_warmup_ms=481.1, was 1929.1
run `53318820989` (-75%, same bg_status=pending
condition, chat_step_ms=None not cost-moved),
mount_warmup 1109.3ms (was 1052.5ms, same band),
tantivy_build_ms=30344.1, search_mode=tantivy-bigram
search_total=500000, slow_count=0, check_fail_count=0,
steady p95 max 713.0ms vs unchanged 2000ms gate.
Residual titles participant judgement disclosed;
cross-version 0/4 PINNED and whole-CI owed unchanged
(latest ci.yml queued `53319502021`).
Seven-debt repayment is not claimed.
database-0fdfe311e9cc list warmup cold margin now
closed VERIFIED (QG-passed, run `53320641205`,
list_warmup_ms 481.1 was 1929.1, bg_status=pending,
chat_step_ms=None, slow_count=0).

Tantivy cold-build third pass (database-6b7a49c9c0c1,
awaiting QG): chosen over titles participant judgement
(smaller residual, titles 155.4ms/50 local) because
tantivy_build_ms=30344.1 run `53320641205` remained the
largest disclosed cold cost. Two bounded terms landed
(semantics/2000ms gate unchanged, no cost moving):
cached-verdict segment replay in search_tokens
(local 20k segment 864->523-618ms) and long-string regex
control scan in index_value (local 20k bodies
367->163ms, full-codepoint equivalence zero mismatches
except variation selectors, VS neighbour fallback kept).
Actions session-scale run `53321810507` success @88e8a2a01
tantivy_build_ms=50895.9 and run `53322501751` success
@ba9a15f31 tantivy_build_ms=45937.4 (-9.7% between the two
code states on the same slow-runner band: mount_warmup
1734.7->1696.5ms, list_warmup 761.0->750.0ms,
bg_status=pending, chat_step_ms=None, search_mode=
tantivy-bigram search_total=500000, slow_count=0,
check_fail_count=0, steady p95 max 1035.2ms vs unchanged
2000ms gate). Honest residual: both runners were
uniformly ~1.6x slower than the 30344.1 baseline run
(mount_warmup 1109.3ms there), so an absolute margin vs
30344.1 is NOT proven by these runs and is not claimed;
the residual cold cost remains disclosed, titles
participant judgement remains the next disclosed
residual. Cross-version 0/4 PINNED and whole-CI owed
unchanged (latest ci.yml queued `53321752707`).
Seven-debt repayment is not claimed.
database-6b7a49c9c0c1 tantivy cold-build third pass now
closed VERIFIED (QG-passed, runs `53321810507` and
`53322501751`, tantivy_build_ms 50895.9 -> 45937.4
-9.7% same slow-runner band, bg_status=pending,
chat_step_ms=None, slow_count=0; absolute margin vs
30344.1 NOT proven, titles participant judgement next
residual disclosed).

Titles participant judgement cold margin
(database-8666671a3a89, awaiting QG): root cause local
decomposition titles bulk 155.4ms/50 unique keys, ~97%
judged_participant_id labelled/secret scan chain
(~3.1ms/key, memo never hits a cold page; cProfile
identity_refused -> labelled_bad -> profile/retention
secret scans). Bounded fix semantics/2000ms gate
unchanged, no cost moving: exact canonical session-digit
titles key gate in chat_value (preceding segments no
labelled stem leet-folded, no squashed labelled label, no
xox secret prefix, no PII/plaintext prefix via the cheap
authorities), every other spelling keeps the full
participant judgement, equivalence sampled over
labelled/PII/secret/reserved vocabularies zero mismatch.
Local 50 cold unique keys 153.6ms -> 12.0-13.1ms.
Actions session-scale run `53324540285` success
@29171c991, SESSION_SCALE_EVIDENCE list_warmup_ms=483.2
(was 750.0 run `53322501751`, runner band differs:
mount_warmup 1591.0ms was 1696.5ms, so the exact delta is
not claimed as gate-only), bg_status=pending,
chat_step_ms=None, tantivy_build_ms=39015.8 (absolute
margin vs 30344.1 baseline still NOT proven and not
claimed), search_mode=tantivy-bigram search_total=500000,
slow_count=0, check_fail_count=0, steady p95 max
1140.1ms (mount concurrency) vs unchanged 2000ms gate,
list p95 88.8/92.7ms. Honest residual: tantivy cold build
39015.8ms and mount_warmup 1591.0ms remain disclosed cold
costs; no gate was lowered and no cost hidden.
Cross-version 0/4 PINNED and whole-CI owed unchanged
(latest ci.yml queued `53325000508`, prior runs cancelled,
latest non-cancelled terminal failure `53218272052`).
Seven-debt repayment is not claimed.
