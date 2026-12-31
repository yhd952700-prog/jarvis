# AUTH-CHECK-I 2026-12-28

Scope: auth residual new shapes; a-h judged faces not redone. Probe
temp-only fake values first, all hits. Judgement stays sole authority
`src/common/auth_value.py`. 24-house mockery stays on until they mock
us as ruthless.

## True defects fixed
1. Variant slash/colon/backslash and parenthesized-letter identities
   (`alice⁄bob`, `agent∶alice`, `alice\bob`, `⒜lice`) rode issuer/
   scope/aud/hash/metadata keys beside the bare name. Now rejected;
   real `/` and `:` stay (issuer URLs, `read:docs`), café/AT&T stay.
2. Wrapped reserved identities (`«null»`/`[null]`/`(none)`) rode as
   issuer. Now rejected.
3. Wrapped reserved claim keys (`[sub]`/`«sub»`) rode as extras beside
   the real `sub`. Now dropped/refused as reserved.
4. Invisible-only text/metadata values (variation-selector/ZWJ/
   combining-mark only) rode as judged text. Now rejected; emoji and
   café stay, empty metadata value stays.
5. Leet sensitive keys (`p@ssword`/`s3cret`/`t0ken`/`api-k3y`) rode
   as innocent metadata keys. Now dropped; author/sha256 stay.
6. Regression repair: session params judgement refusing sensitive
   keys whole broke auth metadata drop semantics (4 auth d/h reds at
   baseline). Auth face strips sensitive keys before params judgement.

## Verification
Guard `tests/test_auth_check_i_20261228.py` red 5 -> green 5.
Narrow regression auth a-i 46 passed (`--noconftest`, high load,
terminal state CI). Ruff F,E9 clean. Tests zero deletion.

Residual: stock bad rows not rewritten/deleted. Deployment: variant/
wrapped identities and invisible-only text now refused, leet
sensitive keys now dropped. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real account.
