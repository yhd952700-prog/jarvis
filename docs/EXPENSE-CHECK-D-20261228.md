# Expense check D (2026-12-28)

Scope: expense residual reserved/alias/amount-shape faces; expense B and ledger a-g judged faces not redone. Probe temp-only first, all hit. Judgement sole authority `src/common/ledger_value.py`; parse candidate filtering in `src/calendar_ledger/ledger.py` (same extraction face as expense B).

Defects fixed:
1. Reserved placeholders rode: `null`/`none`/`undefined`/`n/a` (case/fullwidth spellings) stored as expense id/category/merchant/account and presented. Now `_clean_text` refuses squashed placeholder spellings; `null corp`, café, Chinese labels keep. Stored rows read-cleaned/skipped, not rewritten/deleted.
2. Windows-alias/path expense identities rode: `CON`, `con.txt`, `nul`, `COM1`, `a/b`, `a\b`, `id.`, `id:ads` as expense id/account. Now `ledger_id_or_none` delegates segment judgement (`alias_component_or_none`) and `expense_account_or_none` judges as a ledger id (empty stays legacy root). Category/merchant labels keep (`CON` category still reads).
3. Invoice amount shape inflated/truncated: `合计 .50` parsed 5000 cents (label gap ate the dot), `合计 10.999` truncated to 1099, zero and beyond-ceiling (`10000000000000.01`) drafts presented amounts `add()` could never accept. Candidates now refuse dot-prefixed, extra-decimal-digit, zero, and >`MAX_EXPENSE_CENTS` shapes; exact ceiling and grouped amounts keep. Merchant `null` reads empty via (1).

Guard `tests/test_expense_check_d_20261228.py` red 4 then 4 passed. Narrow regression expense b/d + ledger b/e/g + calendar round2 + dual-engine ledger judgement + invoice b: 49 passed (`--noconftest`, high load; CI terminal authoritative). Ruff F,E9 clean. Premerge script not in tree, not run (honest). Stock bad rows not rewritten/deleted. Deployment: reserved/alias expense identities and placeholder category/merchant now refuse on write. Unverified: CI terminal, full conftest, resident old tree, Windows real machine, real OCR/account.
