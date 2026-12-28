# Consent check h (2026-12-28)

Scope: consent residual alias/path identity, separator-split
secret, private-use/unassigned glyphs, far-future epoch.
Consent a/b/c/f/g, grant a-i, gdpr a-d judged faces not redone.
Probe first, temp dir only, all shapes confirmed live. Judgement
stays with the sole authority `src/common/grant_value.py`;
Windows stem judgement delegates `path_value._windows_alias_stem`.

## True defects fixed

1. Windows alias / path identity rode consent faces: `CON`,
   `con.txt`, `nul`, `COM1`, trailing-dot `alice.`, slash
   `a/b`, traversal `../alice` were grant identities beside the
   bare name -- a withdrawal for alice never reached the
   `alice.` grant, and scope/map/stored lists carried them as
   principals. Now refused in `grant_id_or_none` (every consent/
   grant/scope/map/stored face inherits). Version dots (`1.0`),
   model colons (`llama3:8b`), emails, spaced purposes, café/
   Chinese, `con artist` keep.
2. Separator-split secret rode identity/reason/evidence:
   dot/middle-dot/underscore spellings (`sk-.`, `s.k-`, `sk_-`,
   `ghp/.` + token) bypassed the space/slash split scan.
   `_split_secret` now judges delete-separators, fold-to-dash,
   fold-to-underscore and separator-run-collapse spellings.
3. Private-use (Co) / unassigned (Cn) glyphs rode identity,
   reason and evidence as shadow spellings. Now refused.
4. Far-future consent epoch read as never-expire: a stored
   expiry in year 9999 bypassed the 100-year consent lifetime
   cap. `consent_epoch_or_none` now caps at 2100-01-01, the
   house epoch band; garbage expiry reads expired at callers.

## Verification

Guard `tests/test_consent_check_h_20261228.py` red 4 -> green 4.
Narrow regression consent/grant/gdpr/hipaa/rbac batches
(--noconftest, high load, CI terminal state authoritative):
see journal. Ruff F,E9 clean. Tests zero deleted.

## Residual / deployment

Stock bad rows are skipped/cleaned on read, never rewritten or
deleted here (Hughes approved deletion; needs backup + list +
CI-green round). Deployment: Windows-alias/path consent
identities, separator-split secret text, PUA/unassigned glyphs
and post-2100 consent timestamps are refused from now on;
stock rows carrying them read invalid/expired.

Unverified: CI terminal state, full conftest suite, resident
old tree, Windows real machine, real accounts.
