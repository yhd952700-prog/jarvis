# Currency check B — 2026-12-28

Residual after currency-sweep 20261226 and currency-check
20261228 (trips/shopping/supplier delegate
`locale_value.currency_code_or_none`). Probe temp-only first.

## True defects fixed
1. `external_requests._refresh_flags` second USD judgement:
   shadow USD (`usd`, padded, fullwidth) read non-USD and
   blocked approval, target margin not recomputed, although
   the sole authority reads it USD. Now delegates
   `currency_code_or_none`; unstated (None) currency still
   not blocked and not guessed as USD.
2. Junk currency echoed raw into flags: secret-shaped and
   bidi currency strings rode into the block message. Now
   only a judged 3-letter code is shown, else 非法币种.
3. Shopify order/customer `currency` rode raw from API data
   (dict/int/bool/secret/bidi/fullwidth second bucket),
   unlike Stripe which delegates. Now
   `currency_code_or_none(...) or ""` (unknown).

## Verification
Guard `tests/test_currency_check_b_20261228.py` red 3 ->
green 3. Narrow regression currency-check/sweep +
external_requests/hardening 68 passed (`--noconftest`
labelled, terminal state is CI). Ruff F,E9 clean.
Premerge script not in tree, not run honestly.
Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows, real Shopify/external accounts.
