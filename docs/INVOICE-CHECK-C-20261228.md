# Invoice check C 2026-12-28

Scope: invoice residual separator/name/rate shapes
(invoice-check-b judged garbage commas/fullwidth/filler/
long id/100.999/rate999/huge cents, not re-done).
Probe temp-only hit all defects below. Judgement
authority `src/common/invoice_value.py`; field
acceptance/warnings remain TS core.

True defects fixed:
1. Space/underscore grouping `1 000.00`/`1_000.00`
   captured only `1` (100 cents for 1000 yuan);
   `100.00%` rode as money. Now grouping/percent
   continuations refuse the capture; comma grouping
   and trailing year keep.
2. Leading-zero money `000100.00`/`00.50` shadow
   spelling accepted. Now canonical only; `0.50`/`0` keep.
3. Buyer/seller name: reserved `null`, namespace
   `agent:alice`, enclosing-mark/private-use shadow,
   secret-shaped text rode presented; overlong name
   silently truncated at 60. Now `invoice_name_or_none`
   delegates label + reserved-identity authorities,
   capture widened so overlong refuses; Chinese names
   and marker-truncation quirk keep.
4. Tax rate giant int `10**400` crashed float()
   OverflowError. Now None.

Guard `tests/test_invoice_check_c_20261228.py` red
(import) -> 4 passed; narrow regression invoice b/c +
dual-engine invoice fields 14 passed `--noconftest`
labelled under load. Ruff F,E9 clean. Stock bad rows
not rewritten/deleted (Hughes approved deletion needs
backup+list+CI-green round). Deployment: space/underscore
grouped amounts and shadow names now read absent for
manual review. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real OCR/account.
