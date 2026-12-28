# Expense check E — 2026-12-28

Scope: residual shadow/invisible shapes and invoice-parse amount
shapes. Expense a/b/d judged faces not redone. Probe temp-only,
all hits confirmed before fixing. Judgement stays in the sole
authority `src/common/ledger_value.py`; parse candidate filtering
stays in `src/calendar_ledger/ledger.py` (expense B/D precedent).

## Defects fixed

1. Enclosing marks (U+20D0–U+20F0, U+FE20–U+FE2F), private-use
   (Co) and unassigned (Cn) codepoints rode as expense
   id/account/category/merchant and inside OCR text; an enclosing
   suffix on `manual` folded to the true source. Now refused in
   `_unsafe_text` / `_clean_text`; café, Chinese and plain OCR keep.
2. Fullwidth separators truncated the draft amount:
   `合计 1，234.56` drafted 100 cents, `合计 123．45` drafted
   12300. The amount patterns now accept fullwidth comma/dot and
   candidates normalize NFKC, reading the true amount.
3. Truncated/non-amount shapes drafted as expenses: space
   thousands (`1 234.56` → 100), underscore (`10_000` → 1000),
   e-notation (`1e3` → 100), second dot (`10.5.5` → 1050),
   percent (`100%` → 10000). Now refused as candidates.
4. Foreign currency drafted as yuan: `$100.00`, `€100.00`,
   `HK$100.00`, `100 USD`, `100美元` all drafted 10000 CNY cents.
   Foreign markers in the label gap, before a bare amount, or
   after the digits now refuse the candidate; ¥/元/人民币 keep.
5. A date drafted as an amount: `合计日期 2026年12月28日`
   drafted 202600 cents. A year/month/day suffix now refuses.

## Verification

Guard `tests/test_expense_check_e_20261228.py` red 5 → green 5.
Narrow regression and ruff recorded in the journal. Stock bad
rows are not rewritten or deleted (Hughes approved deletion;
needs backup + list + CI-green round, not done here).

Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real OCR/account.
