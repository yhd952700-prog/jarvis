# Coverage check — 2026-12-26 (redispatch)

Gap closed: create-bot 7 items were owned by batch A2 in prose
only, so the four machine coverage lines in
docs/FIX-PLAN-MERGED-20261226.md covered 80 of 87 ugly items.
The merged plan now carries the fifth machine line:

COVERAGE-CREATE A2=1,2,3,4,5,6,7

All five sets re-derived from the plan lines, each item exactly
once, no missing, no duplicate: COVERAGE-34 = 1..34,
COVERAGE-CREATE = 1..7 (sole owner A2, T1 verifies the avatar
item only), COVERAGE-CONNECTED = 1..15, COVERAGE-THREE =
1..16, COVERAGE-BOTCHAT = 1..15. Owner slots
34+7+15+16+15 = 87, matching docs/BEAUTY-STAT-20261226.md
(ugly total 87) and docs/STAT-CHECK-20261226.md. The stat-check
guard no longer hardcodes the create 7; it derives every set
from the plan lines, so register and plan cannot drift apart
silently. Overlap rule unchanged: numbered owner fixes, other
batches verify only.

Guard: tests/test_coverage_check_20261226.py (red 2 failed
before the line landed, green after), plus the updated
test_stat_check_20261226 and test_fix_plan_merged_20261226
guards. Host under heavy load, tests run --noconftest; CI
terminal remains the proof after ci-watch sync. No UI change,
shape unchanged, not pushed to the public repo.
