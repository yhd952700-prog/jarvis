# HEALTH-CHECK-C 2026-12-27

Scope: health residual shapes not yet judged —
`src/life/health_remind.py` caller verdict backfill, stock-row
shapes, and input coercion. Dual health contracts
(health_value envelope), gateway/system/persistence health
already-judged surfaces not redone. Probe first (temp dir,
fake judge), all defects reproduced.

## Defects
1. Tampered verdict indices `-1` wrapped cross-Space in
   select/due (other Space label leaked), count 999 lied,
   extra secret key rode. Now exact verdict shape consistent
   with staged facts, garbage neutral TypeError.
2. Bogus delete action fell through: keep `-1` kept the wrong
   row, removed 999 lied. Now zero write on garbage verdict.
3. Tampered order/days/keep stored weekdays `[0,99,"x"]`,
   label untruncated. Now order/days/keep cross-checked.
4. Bogus find/ack_dedupe actions faked an ack for a missing
   schedule. Now find index/dedupe action cross-checked.
5. Garbage weekday verdict crashed raw. Now exact int 0-6
   equal to staged parsed weekday.
6. Container kind/day echoed secret in errors; container
   label repr (secret) stored as label; weekdays True/1.9
   coerced to 1; bare-string times split. Now exact-shape
   inputs refused neutral, no echo.
7. Tampered stock rows crashed due/list; `active="false"`
   read active. Now rows judged (clean copy, extra keys
   dropped, only true True active), garbage rows skipped,
   stock never rewritten/deleted.

## Authority
Extended sole authority `src/common/health_value.py`
(`judged_remind_verdict` / `remind_exact_text` /
`remind_clean_row`); TS core keeps health semantics.

## Verification
Guard `tests/test_health_check_c_20261227.py` red 8 -> green
8; regression guard + health a/b + dual life health remind
28 passed (`--noconftest`, high load, CI terminal
authoritative); ruff F,E9 clean.

Residual: stored bad rows untouched (Hughes approved
deletion; backup + list + CI-green round required, not
done here). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, true account.
