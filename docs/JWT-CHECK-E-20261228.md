# JWT check E 2026-12-28

Scope: JWT shadow/reserved identity residuals (jwt first/b/c,
token, bearer, auth judged faces not redone). Probe first,
temp dir, fake values. Judgement stays with the sole authority
`src/common/token_value.py`; shadow folding delegates
`principal_names.shadow_fold_text`, mixed-homoglyph judgement
delegates `path_value.mixed_homoglyph`. No second copy.

## True defects (probe-proven) and fixes
1. Shadow reserved payload keys rode beside judged claims:
   fullwidth/homoglyph/math-bold `sub`/`exp`/`roles`/`metadata`
   and shadow duplicate extra keys (`kind`+`kіnd`) passed
   `judged_jwt_payload` for another consumer to read
   differently. Now the shadow judgement spelling decides
   reserved and duplicate keys; café/Chinese keys keep.
2. Reserved placeholders rode as subject/jti: `null`/`none`/
   `undefined`/`n/a`/`global_legacy`/`__unassigned__`/
   `role:admin`/`principal:alice` (any spelling) and homoglyph
   `аlice` minted beside the missing-owner sentinel. Now
   refused; compatibility spellings (`ａｌｉｃｅ`) are one
   identity (`alice`), `null corp`/`café 团队` keep.
3. Shadow claim labels: homoglyph `аdmin` role minted;
   fullwidth `ａｄｍｉｎ` was a second label. Now homoglyph
   labels refuse, compatibility spellings fold to one label
   (issuer/audience likewise). Header `kid` reserved refused.
4. Shadow sensitive metadata keys leaked: fullwidth/homoglyph
   `password`/`api_key`/`secret` keys rode verbatim through
   `metadata_clean`/`cleaned_jwt_info`. Now the sensitive-key
   judgement folds shadow spellings first; shadow duplicate
   metadata keys keep one identity only.
5. Metadata `-0.0` was a second zero spelling; normalised
   to `0.0`.

## Verification
- Guard `tests/test_jwt_check_e_20261228.py`: red 5 -> green 5.
- Narrow regression jwt first/b/c + token b/c/d/e/f/h/i +
  guard: 62 passed (`--noconftest`, high load labelled;
  terminal state is CI).
- ruff F,E9 clean. Premerge script not in sparse tree, not
  run, stated honestly. Tests zero deleted.

## Residual / deployment
- Stock bad rows not rewritten/deleted (Hughes approved
  deletion; needs backup + list + CI-green round).
- Deployment: reserved-placeholder subjects/jtis and
  homoglyph labels now refuse; fullwidth spellings canonicalise
  to one identity. Re-login if a live token used a reserved
  subject.
- Unverified: CI terminal state, full conftest, resident old
  tree, Windows real machine, real account/IdP.
