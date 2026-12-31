# Consent check g (2026-12-28)

Scope: consent/grant identity residual shadow shapes; consent
a/b/c/f, grant a-g, gdpr a-d judged faces not redone. Probe
temp-dir only, defects proven before fix. Judgement stays with
the sole authority `src/common/grant_value.py`.

## Defects fixed
1. Fullwidth identity was a second identity: grant for
   fullwidth alice/marketing/email was unreachable by an
   alice/marketing withdrawal, and stored lists/maps carried
   both spellings as two grants. Now NFKC one identity
   (cafe/Chinese names kept).
2. Mixed-script homoglyph identity (Cyrillic a in alice)
   rode as a grant identity. Now refused; pure non-Latin
   names keep.
3. Reserved placeholders null/none/undefined/n/a/
   global_legacy (incl. fullwidth) became grant identities.
   Now refused.

## Verification
Guard `tests/test_consent_check_g_20261228.py` red 3 -> green
3; narrow regression consent+grant batches 101 passed
(`--noconftest` under load, CI terminal decides); tests zero
deletion. Stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
