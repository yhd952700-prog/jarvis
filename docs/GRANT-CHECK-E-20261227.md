# Grant check e 2026-12-27

Scope: grant residual exact/secret/unbounded shapes not covered by
grant b/c/d, capability a/b/c, permission/approval/consent checks.
Probe first, temp only; all hits reproduced before fixing.
Judgement stays with the sole authority `src/common/grant_value.py`
(secret shape delegated to `session_value.secret_shaped_text`).

## True defects fixed
1. Huge-int crash: `consent_epoch_or_none(10**400)` /
   `expires_seconds_or_none(10**400)` raised OverflowError (GDPR
   `grant_consent(expires_in=10**400)` crashed the grant face).
   Int range is judged before float conversion.
2. Lease grant id Unicode digits: superscript crashed `int()`,
   Arabic/fullwidth digits were accepted as a lease id. Only
   ASCII digits judge now.
3. Secret/bidi grant reason rode the audit record; new
   `consent_evidence_or_none` likewise refuses secret-shaped /
   bidi IP and user-agent evidence (GDPR write refuses, tampered
   stored evidence cleans to None on history read; withdrawal
   reason goes through `grant_reason_or_none`).
4. `consent_map_or_empty` returned the stored dict by alias with
   garbage/secret/unbounded keys and non-True values riding a
   state rewrite. It now returns a cleaned copy: judged principal
   -> exact True only. `stored_grant_ids` no longer materialises
   a huge stored set whole to cap it.
5. Disabled / `none` / tampered-`'false'` Space grants still made
   the account visible in `list_accounts(space_id=...)` across
   Spaces. Only a live grant (enabled + read/write ceiling)
   grants visibility; garbage `space_id` reads empty.
6. Enum-member grant inputs passed judgement then crashed
   (sqlite binding / JSON audit) because the raw member, not the
   canonical word, was stored/returned. `set_space_grant`,
   `set_tool_grant` and `authorize` now use the canonical judged
   value; the authorize decision grant is canonical/judged too.

## Verification
Guards `tests/test_grant_check_e_20261227.py` red 5 -> green 5.
Narrow regression grant a-e + consent + consent-c + connect +
connect-b + capability-c 52 passed; security-compliance
Consent/Gdpr/Hipaa + consent-b 65 passed (`--noconftest`, high
load labelled; terminal state is CI's). Ruff F,E9 clean.
Tests zero deletions.

Residual: stored bad rows cleaned/skipped on read, not rewritten
or deleted (Hughes approved deletion; backup + list + CI-green
round, not deleted here). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real accounts.
