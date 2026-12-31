# Grant check n (2026-12-28)

Scope: authorization residual shapes; grant a-m judged faces not
redone. Probes in temp dirs only. 24 opponent houses' mockery
stays on per Hughes until it flips to awe at how hard we are on
Jarvis.

## Defects (probe-proven) and fixes

1. **Garbage prefix hid the real grant.** Distinct garbage rows
   (filler/entity/encoded/PUA/trailing-dot/ADS/homoglyph/
   reserved/secret/wrapped spellings) passed the stored-row
   cheap pre-filter, ate the judged-row cap in
   `consent_map_or_empty` / `stored_grant_ids`, and the real
   grant after 10001 of them never read. The pre-filter now
   mirrors the identity shape refusal on the canonical
   spelling (`_canonical_identity` + `_identity_shape_refused`
   extracted from `grant_id_or_none`, one authority, no second
   table), with fast raw rejects for shapes canonical folding
   never rescues and an exact-secret-shape check. Legit
   `human:`/fullwidth spellings still fold to the one identity
   and stay candidates. Split secrets still reach the judged
   scan (bounded as before).
2. **Filler glyphs rode reason/evidence.** Hangul/Braille
   filler and object-replacement glyphs rode grant reason and
   consent evidence as invisible shadow text. Both now refuse
   via the `path_value.filler_or_noncharacter` authority;
   café/prose/user-agent text keeps.

## Verification

Guard `tests/test_grant_check_n_20261228.py` red 2 -> green 3;
narrow regression grant k/l/m/n 15 passed (`--noconftest`,
high load, CI terminal state authoritative). Ruff F,E9 clean.
Tests zero deleted.

## Residual / deployment notes

Stored bad rows are cleaned on read, never rewritten or
deleted (Hughes-approved deletion needs backup + list + a
CI-green round). Filler reason/evidence now refused. Unverified:
CI terminal state, full conftest, resident old tree, Windows
real machine, real accounts.
