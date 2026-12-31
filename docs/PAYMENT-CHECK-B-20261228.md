# Payment-check-b (2026-12-28)

Shadow/invisible/evil residual shapes in payment judgement.
Sole authority `src/common/payment_value.py`; secret shape
delegates audit `_split_secret` + redaction, URLs receipt.

- Evil str/int/dict subclass hooks crashed judgement: exact
  types only, hooks never run.
- Fullwidth status/id/list spellings were second identities:
  NFKC canonical one spelling, Zs plain spaces, list dedup.
- Bidi/invisible/secret text rode description fields: reject.
- Metadata shadow duplicate keys both rode: canonical keys,
  conflict drops the field, bidi values dropped.

Guard `tests/test_payment_check_b_20261228.py` red 4 -> green 5.
Narrow regression stripe+payment 11 passed (--noconftest,
high load labelled; terminal state by CI). Stock bad rows
read-rejected, not rewritten/deleted (Hughes approved delete
needs backup+list+CI-green round). Unverified: CI terminal,
full conftest, resident old tree, Windows, real Stripe.
