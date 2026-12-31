# CURRENCY-CHECK-C 2026-12-28

Residual currency shapes after currency-sweep /
currency-check / currency-check-b (trips, shopping,
supplier, external_requests, Shopify already delegate
`locale_value.currency_code_or_none`; not redone).
Probe temp-only first, all hit. Judgement stays the
sole locale authority; no second copy.

## True defects fixed
1. Model pricing currency rode label judgement:
   USDD / "US D" / ÄBC / 100-char text presented as a
   currency. Now delegates currency_code_or_none,
   junk falls back USD (existing口径), shadow
   spelling (usd/fullwidth/padded) canonicalizes.
2. Catalog pricing map currency rode label/number
   judgement: USDD / "US D" / 123 stored as currency.
   Now currency key (any case) delegates the locale
   authority; garbage makes the whole pricing map
   None. Non-currency text labels unchanged.
3. Currency refusal errors echoed raw input:
   finance/supplier/life-common/shopping/trips
   embedded `{value!r}` -- 5000-char, evil-__repr__,
   and bidi input rode the error verbatim. Now the
   neutral refusal only.
4. Finance list_accounts echoed stored currency
   verbatim (secret-shaped junk rode the read face)
   while post/trial/tax judged it. Now judged:
   shadow canonicalizes, junk reads "" (unknown).
   Stock rows not rewritten/deleted.

## Verification
Guard tests/test_currency_check_c_20261228.py red 5
-> green 5. Narrow regression this batch + currency
check/b/sweep + catalog-g 23 passed (--noconftest,
high-load labelled; terminal state is CI). Ruff
F,E9 clean. Premerge script not in sparse tree, not
run, stated honestly. Tests zero deleted.

Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
