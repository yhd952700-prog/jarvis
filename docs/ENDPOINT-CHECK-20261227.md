# Endpoint check 2026-12-27

Scope: push endpoint residual identity/shape faces. Push first/b,
notify/notification and vapid judged faces not redone. Probes in
temp dirs only; judgement stays in `src/common/notify_value.py`
(`canonical_push_endpoint_or_none`), whitelist/DNS policy stays
in `src/tasks/webpush.py`.

## Defects (probe-proven)
1. Canonical variants duplicated: scheme/host case, trailing-dot
   host and explicit `:443`/`:0443` registered as four
   subscriptions, sent repeatedly, and removal by canonical form
   left variants behind. Now one canonical identity everywhere
   (register, list/count, send dedupe, dead-row removal, remove).
2. Bidi/surrogate/secret-shaped endpoints stored verbatim and
   rode outward in judged rows. Now refused at the authority.
3. Judged rows counted fake-shape keys (length band only). Now
   decoded-shape keys (65-byte p256dh, 16-byte auth) only.
4. Send path passed stored keys to encryption unchecked. Now
   judged before encrypt; bad row counts one failure.

## Verification
Guard `tests/test_endpoint_check_20261227.py` red (missing
authority) then 4 passed. Narrow regression endpoint+push
first/20261227/b+vapid+notify two batches: 36 passed / 2 red,
both missing `pywebpush` in this venv, baseline-identical on
the clean vapid tree (`--noconftest`, high load; CI terminal
is authoritative).

Stock bad rows: read-side cleaned/skipped, never rewritten or
deleted in this batch. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real browser
subscription/push.
