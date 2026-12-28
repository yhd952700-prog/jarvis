# CREDENTIAL-CHECK-D 20261227

Scope: credential residual exact/secret/unbounded shapes in the sole
authority `src/common/credential_value.py`; credential
20261226/20261227/c (skills_guard provider-key, credential_files,
credential_value exact), vault/auth/key/secret/oauth/token batches
not redone. Probe first, temp dirs only, all confirmed.

## True defects fixed
1. Invisible shadow identity: ZWSP/bidi/CGJ/variation-selector/Zl/
   noncharacter principal and vault names accepted; NFD/NFC and
   NBSP spellings were two identities; secret-shaped names rode
   into storage/UI; purely combining-mark names accepted. Now
   `_identity_line` NFC+Zs-folds, refuses invisible/secret-shaped
   (delegating `session_value.secret_shaped_text`), requires a
   visible character; ZWNJ/ZWJ legitimate names and nested vault
   names (`connctr/github`) keep working. Permissions use the same
   judgement. Token session text stays secret-shaped-legitimate.
2. Garbage cap crashed (`cap="x"` TypeError), astronomical cap
   widened the bound, megabyte padding was stripped/scanned whole.
   Now cap is exact 1..100000 and raw length is judged first.
3. `login_timeout_or_none(10**400)` crashed OverflowError; loopback
   port 0 accepted. Both refused; non-canonical loopback spellings
   (127.1, 2130706433, localhost.) stay fail-closed refused.
4. JSON: `1e999` read inf, multi-MB strings and 500-deep nesting
   accepted. Now text capped 1MiB (matching callers), floats must
   be finite, depth <=32 and nodes <=10000 judged iteratively;
   duplicate keys still refuse the whole object.
5. `plain_body_or_empty` returned the caller dict alias (judged
   body could be refilled after judgement). Now a bounded plain
   copy (depth 8, nodes 10000, non-plain/non-finite read None).
6. Auto-login payload: fake `saved_at="banana"` and secret-shaped
   `client` rode through. Now saved_at must be a real past
   timestamp (300s tolerance) or reads empty, client is
   identity-judged with desktop fallback.
7. Invisible-only/control secrets and newline/bidi data dirs
   accepted. Now refused; ordinary passphrases keep working.

## Verification
Guard `tests/test_credential_check_d_20261227.py` red 7 -> green
7 passed (`--noconftest`, high load labelled, CI is terminal).
Caller import check ok. Ruff F,E9 clean. Tests zero deletion.

Residual: stock bad rows read-cleaned/skipped, not rewritten or
deleted (Hughes approved deletion; needs backup+list+CI-green
round, no data deleted here). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real accounts.
