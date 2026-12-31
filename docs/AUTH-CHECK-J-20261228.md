# AUTH-CHECK-J 2026-12-28

Auth residual new shapes; a-i judged faces not redone. Probe
temp-only fake values first, all hit. Sole authority
`src/common/auth_value.py` (variant delegates catalog
`_encoded_variant_refused`, overlay delegates principal
`overlay_mark_refused`, synonym secret delegates compliance
`_contains_secret_joined`, PII delegates redaction
`pii_violations`; no copies).

## True defects fixed

1. Variant-punctuation / wrapped / overlay identities
   (`alice•bob`, `alice⦂bob`, `alice⸱bob`, `alice։bob`,
   `alice।bob`, `alice∷bob`, `alice⧵bob`, `alice•`, `[alice]`,
   `«alice»`, `(alice)`, `a̶lice`) rode issuer/scope/aud/jti/hash
   beside the bare name. Now refused; `alice.bob`, `mary-ann`,
   `read:docs`, issuer URLs, `café`, `alice smith` retained.
2. Synonym-labelled secrets (`magic_link` / `invite_code` /
   `reset_code` / `verification_code` / `magic-link` /
   `magic link <value>`) rode text/metadata/api-key metadata/
   claims/payload extras verbatim. Now refused via compliance
   joined-secret authority (hyphen/space label folded first);
   `password manager`, `token count is 3` prose retained.
3. PII-labelled values (身份证号/手机号/voter id) rode the same
   faces. Now refused via redaction `pii_violations`.
4. Shadow keys (`name•`, `name。`, `[name]`, `«name»`, overlay)
   rode beside the bare key in metadata/api-key metadata/claims.
   Now refused; `author`/`sha256` retained.
5. Wrapped/variant-tail/leet token type (`[access]`,
   `access。`, `acc355`) read phantom/invalid; now reads the
   true word, garbage still invalid. Leet scope spelling
   (`admin` + `4dmin`) rode as two scopes; now one identity.

## Verification

Guard `tests/test_auth_check_j_20261228.py` red 5 -> green 5.
Narrow regression auth a-j 50 passed / 1 red (`--noconftest`
labelled): auth-b tampered-rows validate, baseline same red
proven by restoring baseline `auth_value.py` (sparse tree
missing expiry judge core, fail-closed), not this batch.
Ruff F,E9 clean. Premerge script not in sparse tree, not run,
honest. Tests zero deletion.

## Residual / deployment

Stock bad rows not rewritten/deleted (Hughes approved deletion,
needs backup + list + CI-green round; no data deleted here).
Variant/wrapped/overlay identities and shadow keys now refused;
synonym-secret/PII-labelled values now refused; shadow token
type now reads true. Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real
account.
