# AUTH-CHECK-D 2026-12-27

Scope: auth residual exact/secret/unbounded shapes in sole authority
`src/common/auth_value.py` (a/b api_keys, c auth_value exact/secret
already judged, not redone). Probe temp-only first, all hits true.

## Defects fixed
1. Shadow spellings: NFD/NFC + NBSP scopes/issuer/aud/jti split
   identities; CGJ/variation-selector/noncharacter suffixes rode.
   Now NFC/Zs-canonical label judgement, deduped scopes/aud.
2. Padded reserved payload keys ("sub "/"type ") canonicalised in
   metadata and overwrote judged sub/type. Now rejected.
3. Sensitive metadata keys cookie/session/bearer/otp/auth rode
   verbatim (author kept); normalised duplicate keys first-wins.
4. api_key_metadata: secret-shaped values under innocent keys,
   cookie keys, invisible keys, noncharacter values rode.
5. Payload time consistency: exp<=iat, nbf>=exp, far-future iat
   rode as judged.
6. Invisible-only auth_secret/password and NUL password accepted;
   auth_text CGJ/noncharacter rode; api_key_id secret-shaped rode;
   api_key_scopes CGJ/secret allowed names granted.

## Verification
Guard `tests/test_auth_check_d_20261227.py` red 6 -> green 6.
Narrow regression guard + auth a/b/c 22 passed (--noconftest,
high-load labelled; final state CI). Legitimate JwtManager
mint/verify (deduped scopes) + password auth measured ok.
Ruff F,E9 clean. Premerge script not in sparse tree, not run
(honest). Tests zero deletion.

Stock bad rows read-face cleaned/rejected, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
