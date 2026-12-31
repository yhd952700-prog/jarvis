# Expense check F 2026-12-28
Residual shapes only; a/b/d/e judged faces not redone. Probe temp-only first.
1. Percent-encoded expense id/account (alice%3aads, %61lice) rode as second identity unreachable by get/delete/filter. Refused in ledger_id_or_none; bare % keeps.
2. Split secret s@k-/s#k- rode OCR text; secret/PUA/leading-mark rode expense note (shared note authority only caps length). _secret_shaped compact separators widened; new expense_note_or_none sole judgement wired into add().
3. Foreign currency fullwidth ＄, lowercase usd, 円/KRW/韩元/泰铢/฿/VND/₫/卢布/CHF/瑞士法郎 drafted as yuan. Marker scan NFKC+upper, list widened.
4. Fullwidth minus －123.45 flipped sign; NBSP/narrow-space/apostrophe thousands truncated (1<NBSP>234.56 -> 1 yuan, bare 234.56 survived apostrophe). Refused.
Guard tests/test_expense_check_f_20261228.py red->green 4; narrow regression expense b/d/e/f 19 passed --noconftest labelled; ruff F,E9 clean; premerge script not in tree not run honest. Stock bad rows not rewritten/deleted. Unverified: CI terminal, full conftest, resident old tree, Windows, real OCR/account.
