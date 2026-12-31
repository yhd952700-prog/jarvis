# Capability check d (2026-12-27)

Residual exact/secret/unbounded + consistency shapes; first batch
(grant body), b (exact/metadata/registry seal), c (cap params,
secret, tampered overwrite, sovereignty seal) not redone. Probes
in temp dirs only, all confirmed before fixing. Judgement stays
with sole authority `src/common/capability_value.py` (secret shape
delegated to `session_value.secret_shaped_text`).

## True defects fixed
1. Invisible identity text: Zl/Zp line/paragraph separators, CGJ
   and variation selectors (Mn) split one visual target/token
   into shadow spellings; `_invisible` now refuses Cf/Zl/Zp/CGJ/VS
   in single_line/token/actions.
2. Display/audit text: new `audit_text_or_none` refuses
   secret-shaped / bidi / Zl/Zp / CGJ prose (ZWNJ/ZWJ and emoji
   VS stay legal); registry description, sovereignty
   reason/revoke_reason/active reason and export note use it.
   Raw `text_or_none` stays raw for owner content (diff text).
   `description_text_or_none` and metadata bidi values judged.
3. Registry name is single-line judged (secret/bidi/newline name
   refused); entry dates judged: no future stamps (300s slack),
   no deprecated_at on a live entry, no out-of-order stamps.
4. Registry seal fingerprint now covers metadata and stamps:
   tampering either behind the registry reads absent. `count()`
   counts sealed-valid rows only, never junk rows.
5. Deprecate judges alias storage before mutating: a tampered
   alias dict no longer crashes after the status flipped
   (half-applied deprecation).
6. Sovereignty: no future-dated grant/active delegation
   (300s slack), revoked_at must not precede granted_at or be
   future, revoke_reason requires revoked_at.

## Verification
Guard `tests/test_capability_check_d_20261227.py` 6 passed
(--noconftest, high load labelled; CI is terminal). Narrow
regression and ruff recorded in the programme journal.
Stock bad rows read-clean/absent, never rewritten or deleted
(Hughes approved deletion; backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
