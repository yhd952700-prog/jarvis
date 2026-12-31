# AUTH-CHECK-G 2026-12-28

Scope: auth residual namespace/Windows-alias identities,
enclosing/PUA/unassigned shadow text, separator-split secrets,
sensitive-key synonyms. Prior auth a-f faces not redone; probe
temp-only fake values first, all hits. Judgement stays sole
authority `src/common/auth_value.py`; reserved identity delegates
approval authority, device stem delegates path authority, secret
shape delegates session authority. 24-house mockery stays on
until they mock us as ruthless (Hughes).

True defects fixed:
1. Namespace second identities (`agent:`/`bot:`/`space:`/
   `human:alice`/`human/alice`/`owner:`/`system:`/`company:`/
   `admin:`/`user:`, fullwidth spelling) rode scope/issuer/aud/
   jti/hash/event/api-key-id beside the bare name. Now refused;
   `read:docs`/`llama3:8b`/`console`/issuer URLs/café keep.
2. Windows alias identities (`CON`/`con.txt`/`nul`/`COM1`/
   `lpt9.log`/trailing dot) rode the same faces. Now refused.
3. Enclosing marks (U+20D0-U+20F0/U+FE20-U+FE2F), private-use
   and unassigned codepoints rode issuer/text/metadata/password
   as shadow spellings. Now refused; café/Chinese keep.
4. Separator-split secrets (`s.k-`, `sk/-`, `ghp/.`, `sk_-`
   + token) rode metadata/claims/text under innocent keys.
   Now refused; `docs/guide: intro`/`gpt-4.1` keep.
5. Sensitive synonyms `pwd`/`cvv`/`authorization`/`signature`/
   `signing_key`/`encryption_key`/`master_key`/`recovery_code`/
   `backup_code`/`csrf` rode metadata/claims verbatim. Now
   dropped; `author`/`monkey` keep.

Verification: guard `tests/test_auth_check_g_20261228.py` red 4
then green 4; narrow regression auth a-g 35 passed
(`--noconftest`, high-load labelled, CI is terminal); ruff F,E9
clean; premerge script not in sparse tree, not run, honest;
tests zero deletion.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; this line deleted no
data). Deployment: namespace/alias auth identities, shadow text
and split-secret values now refused; stock such rows read
invalid. Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real account.
