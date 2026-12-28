# Capability check c — 2026-12-27

Residual exact/secret/unbounded shapes after capability-check
(2026-12-26) and capability-check-b. Probe-first in a temp
directory; every defect below reproduced before the fix.
Judgement stays with the sole authority
`src/common/capability_value.py` (secret shape delegated to
`session_value.secret_shaped_text`).

## Defects fixed

1. **Cap parameters widened every bound.** Evil/huge/inf
   `max_chars`/`max_seconds`/`max_days` let 100k-char
   single-line/text/token, a 1e18 TTL and 1e9 days through;
   `allow_empty="false"` read as allow-empty. Caps are now
   exact ints under fixed ceilings (text ceiling keeps the
   64MiB patch face), TTL caps exact finite, `allow_empty`
   exact bool.
2. **Secret/bidi riding in line/token faces.** Secret-shaped
   and Cf (bidi/ZWJ) text rode through `single_line_or_none`
   (targets, document ids) and `token_or_none` (ids,
   principals) into audit/grant records. Both now refuse.
   Free-text (`text_or_none`, patch content) is unchanged
   apart from cap judgement.
3. **Astronomical epoch.** `finite_epoch_or_none(1e308)`
   passed, minting effectively immortal grant times. Now
   bounded to [0, 9999-12-31] per `timestamp_value`.
4. **Tampered registry row overwritten wider.** A stored
   capability mutated behind the registry read as absent
   (seal, check b) — but re-registering the same full_id
   then treated it as new, silently widening scope and
   transferring owner (L1/o1 -> L7/attacker passed scope
   check). Re-register over an integrity-failed row now
   refuses. Registry containers/index buckets are exact-
   type guarded; `is_compatible_with` no longer crashes on
   an evil `version` property.
5. **Sovereignty grants had no seal.** A hand-inserted or
   tampered stored grant (target widened to `*`) opened a
   delegation window; garbage stored values crashed
   list/revoke/principal-revoke or rode out of `get_grant`.
   Grants now seal at issue/revoke like the capability
   registry: stored grants read only when exact, re-judged
   and seal-matching, otherwise absent. `set_active_
   sovereignty` requires the exact type with judged fields
   (garbage grant_id/target/granted_at and subclasses
   refused; wildcard target never active).
6. **Export grant evil dict.** `_clean_grant` accepted an
   evil dict subclass whose `get()` forged a
   `knowledge_all` grant and crashed on a list; stamps /
   document_id / note now exact-typed. The partial
   `_is_active` expiry-only semantics are a documented
   contract (grant-check-d) and unchanged.

## Verification

- Guards `tests/test_capability_check_c_20261227.py`:
  5 passed (probe red before, green after).
- Narrow regression (`--noconftest`, high load, AUDIT_DB_PATH
  in temp dir): capability-check + grant-check-d + this
  batch 15 passed. capability-check-b has 1 pre-existing
  red on the clean baseline (`metadata_or_none` huge text
  now reads None via shell metadata, test expects
  truncation) — verified identical with changes stashed,
  not introduced here.
- ruff F,E9 clean on touched files; tests zero deletions.

## Residual / unverified

Stored bad rows read absent, never rewritten or deleted
(Hughes-approved deletion needs backup + list + CI-green
round; no data deleted here). CI terminal state, full
conftest suite, resident old tree, Windows real machine
and real accounts unverified.
