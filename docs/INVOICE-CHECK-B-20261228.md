# Invoice check B 2026-12-28

Scope: labelled invoice-field extraction residual shapes
(first invoice-check 2026-12-26 was execution-risk stopped
with no code; expense-check-b judged parse_invoice_text
sign/comma/merchant shapes, not re-done). Probe temp-only
hit all defects below. Judgement authority for extracted
values: `src/common/invoice_value.py`; field acceptance
and warnings remain TS core `office.invoice_fields`.

True defects fixed:
1. Garbage comma money `1,2,3.45` read 12345 cents;
   huge money read unbounded cents. Now grouping-valid,
   cents capped 10^15, else None.
2. Fullwidth invoice number unmatched; fullwidth money
   `１００．９９` truncated to 10000 cents; bidi/ZW filler
   rode into buyer name. Now NFKC one spelling, Cf filler
   stripped, text bounded 20000.
3. Overlong invoice number/code truncated to a fake
   valid id. Now boundary lookahead rejects.
4. `100.999` captured as 100.99. Now not captured.
5. Tax rate 999% accepted. Now [0,100] else parse warning.
6. Lowercase tax id/code unmatched; now matched and
   canonicalized upper.

Guard `tests/test_invoice_check_b_20261228.py` red
(module missing) -> 5 passed. Narrow regression labelled
`--noconftest` under load; expense guard not in sparse
tree. Ruff F,E9 clean. Stock bad rows not rewritten or
deleted. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real OCR.
