# SECRET-CHECK-F 20261228

Scope: secret residual namespace/alias/reserved/shadow identity
shapes and weak new passphrases; secret a/b/c/d judged faces not
redone (e stopped unstarted, claim taken over). Probe temp-only
fake values first, all confirmed. Judgement stays sole authority
`src/common/secret_value.py`, delegating reserved identity to
approval authority and Windows-alias/component/homoglyph to path
authority, no local copy. 24-house mockery stays on until they
mock us as 变态真狠; this batch repays "secret identity has a
second spelling beside the bare one".

## Defects fixed
1. Namespace/reserved second identity: `agent:`/`bot:`/`space:`/
   `human/`/`owner:`/`system:`/`company:` prefixes and reserved
   placeholders `null`/`none`/`undefined`/`n/a`/`global_legacy`/
   `__unassigned__` rode secret names and Space keys beside the
   bare identity. Now rejected; nested refs `connctr/github`,
   `db/password`, colon refs `model_hub:account:<id>`, café/CJK
   kept.
2. Windows alias segments: `CON`/`con.txt`/`nul`/`COM1`, 8.3
   alias and trailing-dot segments rode secret names; Space keys
   also accepted `a/b`, `../alice`, `alice:ads`. Now rejected.
3. Shadow glyphs: enclosing marks (U+20D0 range), private-use and
   unassigned code points, mixed homoglyph rode name/Space. Now
   rejected.
4. Weak new passphrase: common words, repeated character,
   short-period tiling, monotonic sequence and private-use/
   unassigned-only shapes read as length-8 substance. Now
   rejected for new/rotate; historical unlock unchanged.

## Verification
Guard `tests/test_secret_check_f_20261228.py` red 4 -> green 4;
narrow regression secret a/b/c/d/f + space ownership 33 passed
(`--noconftest` high-load labelled, CI terminal); ruff F,E9
clean; tests zero deletions. Regression caught colon internal
refs and empty-segment traversal during the batch, both fixed
in-batch and re-run green.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round, not done here).
Deployment: namespace/alias/reserved secret names and Space
keys, shadow glyphs, weak new passphrases now rejected.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
