# INVOICE-CHECK-F 2026-12-28

Probe-proven (temp-only) and fixed, sole authority
`src/common/invoice_value.py` (labelled-text judgement
delegated to the mascot authority) + adapter patterns
in `src/office/invoice_fields.py`:

1. Foreign-currency Chinese suffix rode as CNY:
   `100.00美元`/`欧元`/`港币`/`英镑`/`日元`/`韩元`/
   `台币`/`新台币`/`澳元`/`加元`/`新加坡元`/
   `新西兰元` presented as yuan cents; now refuse.
   `100.00人民币`/`100.00元`/`¥100.00`/`100.00CNY`
   keep. Foreign-symbol prefixes already refused.
2. Variant-separator / spaced money truncated:
   `100•50`/`100·50`/`100⁄50`/`100。50`/`100 .50`/
   `100 50` presented 100 yuan; now refuse.
   `100.50` and sentence-end `100。购买方` keep.
3. Variant dash/separator id continuation truncated:
   `12345678‐90`/`–90`/`—90`/`−90`/`•90`/`·90`/
   `⁄90`/`。90` presented the shorter number; now
   refuse. Bare number and `，购买方` following keep.
4. Labelled PII / bank-pin / leet-sensitive riding the
   buyer/seller name (`甲公司 身份证号-<n>`,
   `magic_link-<v>`, `bank_account-<digits>`,
   `pin code 1234`, `credit-score-750`, `信用分 750`,
   `passw0rd`) presented as part of the company name;
   now refuse via the mascot labelled-text authority.
   鎏灏国际贸易有限公司 / 甲地址咨询有限公司 keep.

Guard `tests/test_invoice_check_f_20261228.py` red 4
-> 4 passed; narrow regression invoice b/c/d/e+f
22 passed `--noconftest` (high load, CI is terminal);
ruff F,E9 clean; premerge script not in sparse tree,
not run (honest). Stock bad rows not rewritten/
deleted. Unverified: CI terminal, full conftest,
resident old tree, Windows, real OCR.
Deployment: foreign-currency-suffixed, variant-
separator and labelled-PII-riding shapes now read
absent (manual review) instead of presenting a
truncated or wrong-currency value.
