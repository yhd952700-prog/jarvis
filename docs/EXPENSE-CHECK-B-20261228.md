# Expense check B (2026-12-28)

Scope: expense residual shadow/consistency shapes; ledger a-g judged faces not redone. Probe temp-only first, all hit. Judgement sole authority `src/common/ledger_value.py`.

Defects fixed:
1. Source vocab: any label (`banana`) stored/presented; now manual|ocr only, shadow/case spellings read true word.
2. Invisible dates: 9999/0001 expense wrote but no period list could show it; `expense_date_or_none` 1900-2200, add + stored-row read.
3. Shadow id get/delete missed canonical row; now judged canonical id both faces.
4. Monthly summary year=None aggregated all years; year+month both required.
5. Invoice parse: negative/accounting amounts flipped positive, garbage comma grouping accepted, filler merchant and secret raw text rode; candidates filtered, merchant/raw judged, input bounded 20000 exact str.

Guard `tests/test_expense_check_b_20261228.py` red then 6 passed. Narrow regression 25 passed (`--noconftest`, high load; CI terminal authoritative). Baseline reds: ledger-b upgrade 2 + calendar round2 (MissingSpace) same on stash baseline. Ruff F,E9 clean. Stock bad rows read-cleaned/skipped, not rewritten/deleted. Unverified: CI terminal, full conftest, resident old tree, Windows, real OCR/account.
