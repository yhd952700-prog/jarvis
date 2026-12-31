# Currency-check 2026-12-28

Residual shadow-currency identity after currency-sweep
2026-12-26 and tax-check-c fullwidth authority.

## Defects (probe-proven, temp dirs only)

- Life trips `add_item` and shopping `add_offer`/`compare`
  judged currency locally (`str().strip().upper()` +
  `isalpha()`): `"ÄBC"` stored as a currency, fullwidth
  `"ＵＳＤ"` stored as a second USD, splitting
  `cost_by_currency` buckets and compare exclusion.
  Stored shadow rows likewise never matched/merged.
- Supplier offers refused the fullwidth spelling the
  locale authority accepts (second judgement).

## Fix

One judgement, `locale_value.currency_code_or_none`
(NFKC canonical, exact str, `[A-Z]{3}`): trips/shopping
gates feed canonical-or-refusal facts to their TS cores;
trips summary canonicalizes stored shadow currency and
refuses junk stored code (no fake bucket, no echo);
shopping compare matches stored shadow spelling and
returns canonical code; supplier blank still defaults
USD, shadow spelling canonical, junk refuses. Evil
subclass hooks no longer run on these gates.

## Verification

Guard `tests/test_currency_check_20261228.py` red 5 ->
green 5. Narrow regression currency-sweep + locale +
dual-engine trips/shopping/supplier 23 passed
(`--noconftest`, high load labelled; CI terminal
pending). Ruff F,E9 clean. Tests zero deleted.

Stock bad rows not rewritten/deleted (Hughes-approved
deletion needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old
tree, Windows, real accounts.
