# AUTH-CHECK-E 2026-12-27

Scope: auth residual shadow/invisible/consistency shapes in sole
authority `src/common/auth_value.py` (a/b api_keys, c exact/secret,
d shadow/reserved/sensitive/time already judged, not redone).
Probe temp-only first, all hits true.

## Defects fixed
1. Fullwidth scope/issuer/aud spellings were second identities;
   mixed-script homoglyph (`аdmin`) and ZWJ/ZWNJ suffixes split
   identity; pure punctuation (`!!!`) rode as scope/issuer/hash.
   Now NFKC-canonical label judgement, joiner/mixed-confusable
   rejected, letter/digit substance required (`*` wildcard scope
   and pure non-Latin issuer names stay).
2. Sensitive metadata key variants rode: fullwidth/homoglyph/
   separated (`pass word`, `api key`) password keys, plus
   passphrase/passcode/pin/jwt/seed/mnemonic/private/cookie2/
   sessionid. Now shadow-folded segment judgement drops them
   (`author` stays).
3. Reserved-claim homoglyph (`sυb`) rode as an extra claim /
   payload extra. Now folded reserved judgement drops/rejects.
4. Evil str-subclass payload key ran its eq hook on the `sub`
   lookup. Now exact-str keys judged before any lookup.
5. api_key_metadata shared DAG expanded unbounded before the
   size check (probe hung); -0.0 and 1e308 floats rode. Now
   node/character budget, -0.0 normalised, float bound 1e15.
6. -0.0 ttl/window/payload-epoch non-canonical. Now normalised
   via judged epoch / +0.0.

## Verification
Guard `tests/test_auth_check_e_20261227.py` red (4 failed + DAG
hang) -> green 6. Narrow regression auth a/b/c/d/e 28 passed
(--noconftest, high-load labelled; final state CI). Ruff F,E9
clean. Premerge script not in sparse tree, not run (honest).
Tests zero deletion.

Stock bad rows read-face cleaned/rejected, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
