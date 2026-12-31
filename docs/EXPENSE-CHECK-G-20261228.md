# Expense check G (2026-12-28)

Residual shapes only; a/b/d/e/f judged faces not redone.
Probe temp-only first, all hit. Judgement stays in sole
authority `src/common/ledger_value.py` (named-entity
delegates grant, edge delegates principal) + parse marker
scan in `src/calendar_ledger/ledger.py`.

True defects fixed:
1. Entity/injection/edge identity second ledger:
   `alice&ampbob`/`alice&copybob`/`alice;bob`/`alice|bob`/
   `alice,bob`/`[alice]`/`.alice`/`alice..bob` rode as
   expense id/account beside the bare id; entity category/
   merchant rode as a second class/shop. Now refused;
   `AT&T`, `100%`, Chinese labels keep.
2. Account-id garbage/duplicate prefix hid true ids:
   10001 garbage or duplicate rows ate the raw cap, the
   true account behind them never listed/deleted. Now
   bounded wide scan collects judged ids to the cap.
3. Foreign currency drafted as yuan: rupee/lira symbols,
   INR/AED/SGD/MYR/IDR/PHP and Chinese names (卢比/里拉/
   迪拉姆/新币/马币/印尼盾/比索) beside judged $/USD.
   Now refused.
4. Truncation drafted the prefix: `100元5角` as 100 yuan,
   `5角` as 5 yuan, `123.45/2`, `123.45:00`, `123.45,678`,
   entity amount `&#49;23.45` as 49.00. Now refused;
   `123.45元整`/`123.45元` keep.

Guard `tests/test_expense_check_g_20261228.py` red 4 ->
green 4; narrow regression expense b/d/e/f/g + calendar
ledger round2 33 passed (`--noconftest`, high load,
terminal state by CI); ruff F,E9 clean; premerge script
not in tree, not run, honest. Tests zero deleted.
Stock bad rows not rewritten/deleted (Hughes approved
delete: backup + list + CI-green round, not here).
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real OCR/account.
