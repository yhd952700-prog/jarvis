# Push check c 2026-12-27

Scope: push residual shadow/invisible/consistency shapes. Push
first/b, notify a-c, endpoint a/b and vapid judged faces were
not redone. Probes ran in temp directories only and hit first.
Judgement stays in the sole authority `src/common/notify_value.py`
(TS core still classifies sender results).

## True defects fixed

1. **Store garbage-prefix truncation**: `_load_store` sliced the
   first 10000 dict rows, so 10000 junk rows hid a real
   subscription from list/status/send. The 1MiB store cap is
   the real bound; judged-row caps still apply on read faces.
2. **Expiry spelling conflict**: registration read
   `expirationTime` first, the row read `expiration_time`
   first. A conflicting pair registered a subscription the
   read face treated as expired (or the reverse).
   `judged_push_expiration_fields` reconciles both spellings
   for registration, row judgement and send liveness.
3. **Judged wire discarded**: `notify_once` validated the
   payload then sent and ledgered the raw one — external/
   secret url, pure-punctuation tag and shadow account rode
   to the sender and into the ledger, and a payload without
   url/tag burned its once-ever slot on a KeyError. The
   judged wire and canonical account are what send/store.
4. **Sender reason/facts**: unbounded, container-repr and
   evil-hook reasons rode IPC and the ledger; an evil dict
   manufactured the result; a giant int spent seconds
   building a 200k-digit fact. Reason is judged
   (`push_reason_or_empty`, shadow known reasons read true)
   before IPC; facts are exact-type and bounded.
5. **Ledger shadow/strict/view**: a shadow-spelled stock key
   never deduped the canonical item (duplicate push); load
   was unbounded, duplicate-key/NaN tolerant and followed
   symlinks; stock entries rode the diagnostic view verbatim
   (secret title, external url, extra fields). Load is
   strict/bounded/no-follow, dedupe lookup canonicalizes,
   and `judged_push_ledger` whitelists the outward copy
   (stored rows are not rewritten by the view).
6. **Service Worker URL splice**: `cleanUrl` accepted
   `/<newline>/evil.example`, which browser URL parsing
   strips into protocol-relative `//evil.example`.
   Whitespace/control/backslash now refuse; control/bidi
   bytes are stripped from notification text; array payloads
   read as empty.

Embedded-IPv4 push hosts were probed and already fail closed;
unchanged.

## Verification

Guard `tests/test_push_check_c_20261227.py` red 5, then green.
Narrow regression and ruff recorded in the journal
(`--noconftest` under load; CI is terminal).

Residual: stock bad rows are read-cleaned/skipped, never
rewritten or deleted here (Hughes-approved deletion needs
backup + list + CI-green round). Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, real
subscription/push.
