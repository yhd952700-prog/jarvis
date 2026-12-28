# APPROVAL-CHECK-K 2026-12-28

Residual approval shapes not judged in batches a-i (j stopped
unstarted). Judgement stays with the sole authority
`src/common/approval_value.py`; no second判定 added.

## True defects (probe-proven, temp-only)

1. **Private-use / unassigned shadow spellings** — Co/Cn
   codepoints rode subject, action, identity, space id,
   approval id, targets, binding kind, rule title, scope
   operation and presentation text beside the visible spelling.
   Sibling authorities (grant/cost/audio) already refused them.
   `_invisible` now refuses Co/Cn on every approval face.
2. **Invisible fillers** — braille blank, Hangul/Khmer fillers
   and object replacement rode the same faces; a
   braille-blank-only subject passed as substance. `_invisible`
   now refuses the established filler set; café/Chinese/emoji/
   braille letters keep.
3. **Decision payload nested invisible keys / -0.0** — a nested
   private-use key in `decision_extra_or_none` was silently
   dropped by `judged_jsonable`, executing a smaller payload
   than built; the same shapes rode values. The full scan now
   refuses invisible/noncharacter strings anywhere. `-0.0` in
   the executed payload normalizes to one zero.

## Verification

- Guard `tests/test_approval_check_k_20261228.py`: red 3 → green 3.
- Narrow regression approval a-k guards: 39 passed / 11 failed
  (`--noconftest`, high load labelled); the failures are the
  sparse-tree sidecar entry missing
  (`sidecar/src/server.ts` not in sparse checkout), the same
  baseline class recorded in approval-check-i; terminal state
  is CI.
- ruff F,E9 clean; premerge script not in sparse tree, not run.
- Tests zero deletions. Stock bad rows cleaned/skipped on read,
  not rewritten/deleted (Hughes-approved deletion needs backup
  + list + CI-green round).

## Deployment notes

Private-use/unassigned/filler approval text and identities are
refused from now on; stored rows carrying them read
empty/invalid. Decision extra_inputs with nested invisible
keys/values refuse the whole建单.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real-account approval.
