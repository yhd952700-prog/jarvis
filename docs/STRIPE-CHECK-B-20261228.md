# Stripe check b — 2026-12-28

Residual shapes after the 2026-12-26 first batch (payment_value
authority, 8 parsers, webhook multi-v1, write amount/currency)
and payment-check-b (shadow/invisible/evil in payment fields).
Probe first (temp dir only), all defects reproduced before fixing.

## True defects fixed

1. **Replay window silently disabled**: `verify_webhook`
   tolerance `NaN`/`inf`/astronomical passed the check
   (`abs(age) > nan` is False), so a 100000-second-old signed
   event verified. Tolerance must now be finite, 0–3600s.
2. **Evil str hooks crash verification**: a `str` subclass
   signature header ran its `split` hook inside
   `verify_webhook`. Payload/header/secret are plain copies
   before any method runs; the header is bounded (8192 chars,
   32 elements) so rotation still works but a 5000-v1 header
   reads invalid.
3. **Raw connect/delete fields**: `livemode: "false"` (truthy
   string) presented as live mode; `deleted: "false"` returned
   truthy from `delete_customer`. Both now judge through
   `payment_value` (`bool_or_default`, `id_or_empty`,
   receipt email), the sole authority — no second judgement.

## Verification

Guard `tests/test_stripe_check_b_20261228.py` red 3 → green 4;
narrow regression stripe first batch + payment-check-b
15 passed (`--noconftest`, high load labelled; terminal state
is CI's). Ruff F,E9 clean. Tests zero deleted.

Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real Stripe account/webhook.
Stock bad rows untouched (read-side judgement only).
