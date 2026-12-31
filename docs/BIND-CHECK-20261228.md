# BIND-CHECK 2026-12-28

Binding residual (binding a/b/c judged faces not redone).
Probe temp-only, fake secret, all confirmed before fix.
Judgement stays in the sole authority
`src/common/binding_value.py`; reserved/namespace judgement
delegates to `principal_names`, Windows device stems to
`path_value`, secret shape to the session authority. 24-house
mockery stays on until they mock us as 变态真狠; this batch
repays "binding identity still has a second spelling".

## True defects fixed

1. Namespace/reserved second identity: `agent:`/`bot:`/
   `space:`/`human/`/`owner:`/`system:`/`company:` prefixes and
   reserved placeholders (`null`, `global_legacy`, ...) rode
   bot/owner/goal/blocked_by identity beside the bare name.
   Now refused.
2. Windows alias identity: `CON`/`con.txt`/`nul`/`COM1`,
   trailing dot, slash/traversal, ADS colon (`alice:ads`,
   `alice::$DATA`), percent-encoded shadow (`alice%3aads`)
   rode the same faces. Now refused; `llama3:8b`, café, CJK
   names stay.
3. Shadow identity: fullwidth spelling resolved to nobody and
   read legacy/promoted past the probation gate -- now NFKC
   folds onto the one lookup key. PUA/unassigned/enclosing/
   invisible-filler/mixed-homoglyph spellings refuse. A stored
   shadow-spelled employee record now matches its canonical
   key in `pump_binding` instead of reading legacy.
4. Shadow text + split secret: PUA/unassigned/enclosing
   glyphs rode reason/goal/result; separator-split secrets
   (`s.k-`, `sk/-`, `sk_-`, `sk@-`, `ghp/.` + token) rode
   reason past the exact scan. Now refused, including
   per-token judgement inside free text.
5. Identity-key conflict/shadow keys: `bot_id` vs
   `assignee_id` and `goal_id` vs `id` naming different
   identities read first-only; a fullwidth shadow `bot_id`
   key read unnamed and allowed. Both now refuse; same
   identity in two spellings is one identity.

## Verification

Guard `tests/test_bind_check_20261228.py` red 5 -> green 5;
narrow regression guard + binding a/b/c 23 passed
(`--noconftest`, high load; terminal state per CI); ruff
F,E9 clean; premerge script not in sparse tree, not run;
tests zero deleted.

## Residual / deployment notes

Stock bad rows are not rewritten or deleted (Hughes-approved
deletion needs backup + list + CI-green round; no data
deleted here). Namespace/alias/reserved binding identities,
shadow glyphs and split secrets are refused from now on;
stock rows of those shapes read invalid/deferred.
Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real accounts.
