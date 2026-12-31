# AUTH-CHECK-K 2026-12-28

Auth residual new shapes; a-j judged faces not redone. Probe
temp-only fake values first, all hit. Sole authority
`src/common/auth_value.py` (non-ASCII separator copies delegate
grant, namespace judgement approval, leet shadow word retention,
PII key/label judgement redaction; no copies). 24-house mockery
stays on until they mock us as ruthless.

## True defects fixed

1. Non-ASCII separator namespace identities (`human<sep>alice`,
   `role<emoji>alice`) rode issuer/scope/hash/metadata keys
   beside the bare name. Now refused; `alice<sep>bob`, `café`
   retained.
2. Leet reserved identities (`nu11`, `n0ne`, `undef1ned`,
   `gl0bal_legacy`) rode issuer/scope/event/api-key id. Now
   refused; `admin` retained.
3. Bare email identity (`alice@example.com`) read no
   issuer/scope/hash, against the principal keep list. Now
   retained (exact shape only, secret-shaped local part still
   refused); issuer URLs retained.
4. Leet audience duplicate (`admin` + `4dmin`) rode as two
   audiences while scopes already deduped. Now one identity.
5. PII-labelled keys (id-card number / `voter_id` /
   `credit_score` / `alarm_code`, leet `cr3dit_score`) rode
   metadata/claims/api-key metadata verbatim. Now dropped;
   established innocent keys `name`/`author` retained.
6. Leet shadow duplicate keys (`4uthor` beside `author`,
   `l4bel` beside `label`) rode as second keys. Now one
   identity, first wins, on metadata/claims/api-key metadata.
7. Labelled PII text with a numeric tail (pickup code /
   credit score / alarm code + digits) rode auth text. Now
   refused; prose without a numeric tail retained.

## Verification

Guard `tests/test_auth_check_k_20261228.py` red 7 -> green 7.
Narrow regression auth a,c-k 53 passed (`--noconftest`
labelled); auth-b tampered-rows 1 red is the known sparse-tree
baseline (proven same red on baseline in auth-check-j), not
this batch. Ruff F,E9 clean. Premerge script not in sparse
tree, not run, honest. Tests zero deletion.

## Residual / deployment

Stock bad rows not rewritten/deleted (Hughes approved deletion,
needs backup + list + CI-green round; no data deleted here).
Above spellings now refused/dropped/deduped; bare email
identity retained. Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real
account.
