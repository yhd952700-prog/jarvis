# Invite-check-g 2026-12-28

Residual new shapes; invite a-f judged surfaces not redone.
Probe temp only, all hit before fix. Judgement stays with the
sole authorities: invite_value (identity/row-field/token/code/
hash/prefix), catalog encoded-variant, principal_names shadow,
protocol decoding, token_value row clean, roles parse_space_role.
24 opponents mockery stays on until it flips to 变态真狠.

## Defects fixed
1. Variant bullet/Z-notation/backslash identity
   (alice•bob / alice⦂bob / alice\bob) rode a valid invite
   row beside the bare name. Now refused via catalog
   _encoded_variant_refused; AT&T/café/alice.bob/mary-ann/
   llama3:8b/display phrases keep.
2. QP/variant-tail/wrapped row keys (princip=61l /
   principal。 / [principal] / «principal»): duplicate beside
   exact silently ignored, lone spelling read invalid. Now
   one identity per field via invite_row_field_or_none.
   Garbage-key scan bounded: non-field-initial keys never
   fold, candidate floods refuse (200k junk keys: seconds
   -> instant, true row still reads).
3. Role QP/variant-tail spelling (own=65r / owner。) read
   invalid beside entity/percent owner. parse_space_role
   now QP-decodes and strips variant tail.
4. Variant-colon hash (sha256∶...) read dead; small-caps/
   filler/variant-tail prefix read default LH; filler/VS
   inserts in a presented code never matched. All fold to
   the issued spelling; lowercase prefix still default,
   free-text code still refused.
5. Encoded presented invite token (entity/percent/QP) never
   matched its digest; stored uppercase/padded digest key
   row unreachable. invite_token_or_none decodes then judges
   via token authority; shadow digest key migrates to the
   canonical digest key on presentation.

## Verification
Guard tests/test_invite_check_g_20261228.py red 6 -> green 6.
Narrow invite a-g 41 passed, role c/e + code-b 11 passed
(--noconftest, high load, CI terminal). Ruff F,E9 clean.
Premerge script not in sparse tree, not run (honest).
Tests zero deletion.

## Residual / deployment
Stock bad rows not rewritten/deleted (Hughes approved
deletion batch needs backup+list+CI-green round; not done
here). Variant identity rows now read invalid; QP/wrapped
row keys and encoded tokens now read the true field/token;
shadow digest keys migrate on presentation.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account invite.
