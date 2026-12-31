# Subscription check 2026-12-27

Scope: push subscription residual faces. Push first/b batches,
notify/notification, vapid and endpoint batches already judged
store strictness, endpoint canonical identity, key decoded
lengths, VAPID signing/encryption and owner gates; not redone.
Probes ran in temp directories only and hit every defect first.
Judgement stays with the single authority
`src/common/notify_value.py`.

## Defects and fixes

1. **Fake EC point registered**: p256dh only had to decode to
   65 bytes -- 65 zero bytes, `0x04`+`0xff`.., compressed-prefix
   and off-curve points all registered, counted, and would fail
   every encryption forever. Now the point must carry the
   uncompressed prefix, coordinates inside the P-256 field, and
   satisfy the curve equation; keys read back canonical
   (padding variants are one identity). Four older test
   fixtures that used fake points now use a real P-256 point.
2. **Expiration ignored**: browser `expirationTime` was dropped
   at the gateway model and never judged -- an already-expired
   subscription registered and counted as live. Now carried
   through as a strict int, judged in the authority
   (exact epoch-ms, capped), stored as `expiration_time`;
   expired/garbage-expiry registration refuses, stock expired
   rows never count/list/send and are not silently deleted.
3. **Account whitespace variant split identity**: a stored
   `" alice "` row counted/listed as alice, but remove/send/
   re-register used raw equality -- removal returned 0, sends
   found no rows, re-registering duplicated the row in the
   store. All store operations now reconcile through the
   judged account identity.
4. **Cross-account count leak**: registration responses and
   account-scoped status returned the whole store's device
   count to any account. Counts are now scoped to the
   requesting account; unscoped internal status still sees all.

## Verification

Guard `tests/test_subscription_check_20261227.py` red 4 first,
green 4 after. Narrow regression guard + push-b + endpoint +
vapid + push-20261226 + notify-20261226: 30 passed / 2 red,
both reds are this venv missing `pywebpush` (same reds recorded
on the clean endpoint-check tree; `--noconftest` under load,
final state is CI). Ruff F,E9 clean; tests zero deletions
(fixture keys updated to a real point, no assertions removed).

Stock bad rows are read-cleaned only, never rewritten or
deleted here (deletion is Hughes-approved but needs backup +
list + CI-green round). Unverified: CI terminal state, full
conftest suite, resident old tree, Windows real machine, real
browser subscription / real push delivery.
