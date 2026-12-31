# Invoice check D 2026-12-28

Scope: invoice residual new shapes; b/c judged surfaces not redone.
Probe temp-only first, all hit. Judgement stays sole authority
src/common/invoice_value.py; patterns in office/invoice_fields.
24 opponents mockery on until they mock us as 变态真狠; this batch
repays: amount/id truncated by continuation presented as real,
second labelled field riding the company name, partial digits at
the text bound presented as the amount.

Defects fixed:
1. Money continuation truncation: 1e3 presented 100 cents, 0x100
   presented 0, 100abc/100/2/100.00~200/100.00-200.00/100.00+50
   truncated, trailing-minus 100.00- presented positive, per-mille
   rode, superscript 100² merged to 1002 yuan. Continuations refuse;
   元/CNY/RMB/USD suffixes and comma grouping keep.
2. Id continuation truncation: invoice number/code/tax-id with
   dash/dot/letter continuation presented the shorter id. Refuse;
   sentence-final 。 keeps.
3. Name field-label injection: "甲公司 税额:100" etc. rode the
   presented buyer/seller name; sentinel/percent in name refuse.
   税率 in a company name without colon keeps.
4. Truncation boundary: text cut mid-amount at 20000 chars
   presented partial digits. Truncated text ends with the
   per-mille sentinel; other-number glyphs read as sentinel.
5. Unbounded money text: 100k digits burned 0.6s in Decimal
   before cap refusal; length bounded first. Rate text canonical
   spelling only (013/.13/13.5.5 refuse), 13%-17%/13%% refuse.

Verification: guard tests/test_invoice_check_d_20261228.py red->5
passed; narrow regression invoice b/c/d + dual-engine invoice
fields 19 passed (--noconftest, high load labelled, CI terminal
state authoritative); ruff F,E9 clean; premerge script not in
sparse tree, not run, stated honestly; tests zero deletion.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; no data deleted here).
Deployment: continuation-truncated amounts/ids, label-riding
names, non-canonical rate text now refuse (read None, manual
review). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real OCR/account.
