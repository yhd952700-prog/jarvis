# INVOICE-CHECK-E 2026-12-28

Probe-proven (temp-only) and fixed, sole authority
`src/common/invoice_value.py` + adapter patterns in
`src/office/invoice_fields.py`:

1. Id continuation tails truncated the presented id:
   underscore/slash/colon/entity (`12345678_90`,
   `12345678/90`, `12345678&#57;0`, code `:12`,
   tax-id `_XYZ`) now refuse the capture.
2. Money continuation tails: `100元5角` presented 100
   yuan, `5角` presented 5 yuan, `100.00USD/EUR`,
   `100.00CNY2`, `100.00&#37;` truncated; now refuse.
   `100.00元`/`100元整`/`100.00CNY` keep.
3. Duplicate labelled fields silently presented the
   first value (shadow total/number/rate/name beside
   the real one). A repeated label with a different
   judged value now refuses that field
   (`invoice_single_value_or_none`); exact OCR repeats
   keep.
4. All-zero invoice code/number/tax-id placeholders
   presented as real identities; now refuse
   (`invoice_id_or_none`).
5. Buyer/seller name second-field riding: 地址/电话/
   开户行/账号 labels, colon-less 税额100, `;`/`|`
   separators and the replacement glyph rode into the
   presented name; now refuse. 甲地址咨询有限公司 keeps.

Guard `tests/test_invoice_check_e_20261228.py` red
(import/probe) -> 4 passed; narrow regression invoice
b/c/d+e 18 passed `--noconftest` (high load, CI is
terminal); ruff F,E9 clean; premerge script not in
sparse tree, not run (honest). Stock bad rows not
rewritten/deleted. Unverified: CI terminal, full
conftest, resident old tree, Windows, real OCR.
Deployment: conflicting duplicate labels and all-zero
ids now read absent (manual review), continuation
tails refuse instead of truncating.
