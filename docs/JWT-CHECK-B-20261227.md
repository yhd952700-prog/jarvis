# JWT check b — 2026-12-27

Residual signature/config shapes; jwt first batch, token b–h,
bearer and auth-c judged faces not redone. Probe first (temp
dirs only), all defects reproduced before fixing. Judgement
stays with the sole authorities `src/common/token_value.py`
(HS/RSA/header shapes) and `src/common/auth_value.py`
(JwtManager HS secret, delegating to token_value).

## True defects fixed
1. **Audience alias widening**: appending to the public
   `handler.audience` list mutated the judged snapshot through
   a shared list; a token for the appended audience validated.
   Snapshot now holds a tuple copy.
2. **Revocation store repointing**: setting
   `handler._revocations.path` to an empty DB resurrected
   revoked tokens. Snapshot now pins the store path, exact
   store type, and no shadowed store methods.
3. **Missing claims read as defaults**: a signed token without
   `token_type` read access and without `aud` read the default
   audience in `TokenPayload.from_dict`. Both now malformed.
   Unknown JWT header params (`zip`/`cty`/…) are refused;
   only `alg`/`typ`/`kid` ride.
4. **JwtManager strictness**: duplicate-key payloads with a
   `jku` header verified via PyJWT last-wins; tampering
   `_secret`/`_access_ttl` widened mint/verify; RS/ES
   algorithms with a string secret constructed and crashed at
   mint; short/repeated secrets minted. Now strict segments
   (`judged_jwt_payload`), judged config snapshot, HS-only
   with token_value secret judgement.
5. **RSA pair judgement**: 1024-bit, mismatched, EC-as-RS,
   garbage and huge PEM pairs constructed and crashed late
   (or minted unverifiable tokens). `rsa_key_pair_or_raise`
   requires bounded parseable RSA ≥2048-bit matching pairs,
   on both constructor and key-file faces. HS key files
   containing PEM markers are refused (headers counted toward
   the byte floor). `get_jwks` crashed on PyJWT 2.15
   (`PyJWK.from_pem` gone); now `RSAAlgorithm.to_jwk`.
6. **Placeholder HS secrets**: `a`*32 / `changeme`*4 /
   `password`*4 met the byte floor. Repeated-period and
   ≤4-distinct-byte secrets are refused loudly (deploy note:
   rotate any such configured secret; test fixtures updated).
7. **Secret path echo / unbounded keep list**: key-file and
   save-keys errors echoed possibly secret-shaped paths;
   `keep_jtis` accepted an unbounded evil iterator (200k
   entries, seconds of secret scans). Errors are neutral;
   keep list must be an exact bounded collection, tracked
   JTIs are judged exact sets.

## Verification
- Guard `tests/test_jwt_check_b_20261227.py`: red 6 → green 6.
- Narrow regression (guard + jwt first batch + token b/h +
  auth/auth-c + revocation/revoke-all + jwt kernel):
  78 passed (`--noconftest`, high load; CI is terminal).
- ruff F,E9 clean on touched files; tests zero deletions
  (fixture secrets rotated to strong values only).

## Residual / unverified
Stock bad rows are read-cleaned, never rewritten/deleted here
(Hughes-approved deletion needs backup + list + CI-green
round). Unverified: CI terminal state, full conftest suite,
resident old tree, Windows real machine, real accounts/IdP.
