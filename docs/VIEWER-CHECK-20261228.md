# Viewer check 2026-12-28

Scope: viewer residual new shapes. Viewer-write sweep/write2
(read-only role write gates) and knowledge a-j judged surfaces
not redone. Probe temp-dir only, all hit before fix. 24
opponents mockery stays on until they mock us as 变态真狠.

## True defects fixed

1. **Shadow/garbage Space role read writable**: the task-wall
   gate compared raw text (`role != "viewer"`), so fullwidth/
   capital/padded/ZWSP/homoglyph viewer — and any garbage role
   — could write tasks. Role judgement now delegates to the
   one Space-role vocabulary (`file_value.judged_role` ->
   `parse_space_role`); garbage fails closed, historical
   empty role still reads member.
2. **Duplicate member rows last-won**: viewer+member rows for
   one principal read writable. Least privilege now: any
   viewer/garbage row denies write. Removal protection is the
   mirror: any owner row keeps creator protection.
3. **Garbage members crashed the gate**: string/dict members
   raised AttributeError. Exact list/tuple of exact dict rows
   only, capped scan, garbage skipped.
4. **Shadow principal/owner second identity**: fullwidth /
   `human:` member and owner spellings never matched the
   canonical principal. Identity delegates to
   `principal_names.principal_or_none`; case stays distinct.
   Root read check requires exact True and a judged owner.
5. **Shadow visibility/scope vanished**: `Viewer.can_see` and
   memory `_can_read` raw-compared visibility/scope, so shadow
   enterprise/team rows were invisible to everyone. Both now
   delegate to `judged_visibility_or_private`; garbage reads
   private/personal.
6. **KnowledgeScope legacy disagreement**: a legacy row's
   None space read uncovered under a legacy-only scope while
   Viewer covered it. None is global_legacy in both.
7. **Owners prefix masking**: 1000 garbage subtree rows hid
   the real owners behind them (`judged_owners` sliced before
   judging). Scan 10000, collect 1000 valid (principal
   authority bounds).

## Verification

Guard `tests/test_viewer_check_20261228.py` red 6 -> green 6.
Narrow regression viewer+viewer-write-sweep+knowledge-j 17
passed, role b/c/sweep 12 passed (`--noconftest`, high load;
terminal state is CI's). Ruff F,E9 clean. Premerge script not
in sparse tree, not run, stated honestly. Tests zero deletion.

Stock bad rows are read-judged, never rewritten/deleted here
(Hughes approved deletion needs backup + list + CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
