# AUTH-CHECK-F 2026-12-28

Scope: auth residual reserved-identity / case-shadow / sensitive-key
shapes in sole authority `src/common/auth_value.py` (a/b api_keys,
c exact/secret, d shadow/reserved/sensitive/time, e
shadow/invisible/consistency already judged, not redone).
Probe temp-only fake values first, all hits true. Prior f attempt
stopped by execution-risk check; claim released and taken over.

## Defects fixed
1. Reserved placeholder / namespace-prefix identities
   (`null`/`none`/`undefined`/`n/a`/`global_legacy`/`role:admin`/
   `principal:alice`/`__unassigned__`, incl. fullwidth) rode as
   scope/issuer/aud/jti/api-key-hash/api-key-id/event-type beside
   the real identities principal judgement refuses. Now refused
   on identity faces; metadata keys unaffected.
2. Case spellings were second identities: scopes
   `admin`/`Admin`/`ADMIN` and aud `api`/`API` rode as duplicates.
   Now casefold-deduped, first spelling kept.
3. Sensitive metadata/claim key variants rode: `cookies`,
   `sessions`, `authkey`, `sessionkey`, `totp`, `mfa`, `2fa`,
   `passw0rd`, `otpcode`. Now dropped (`author` stays).
4. Baseline reds from later session batches, fixed same face:
   `*` wildcard scope read refused; reserved claim shadow
   duplicates (`sub `/`SUB`) read fatal instead of dropped.

## Verification
Guard `tests/test_auth_check_f_20261228.py` red 3 -> green 3.
Narrow regression auth a/b/c/d/e/f 31 passed (--noconftest,
high-load labelled; final state CI). Ruff F,E9 clean. Premerge
script not in tree, not run (honest). Tests zero deletion.

Stock bad rows read-face cleaned/rejected, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Deployment: reserved placeholder scope/issuer/aud/jti/hash/id
now refused; case-duplicate scopes/aud collapse to one.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
