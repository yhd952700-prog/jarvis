# Squad check (2026-12-27)

Scope: squad tasks/subtasks/events residual in `src/team/store.py`.
Member faces were judged by member-check; team reconcile by
team-check; neither redone. Probe first, then guards red -> green.

## True defects found by probe

1. Container title/owner/kind/detail/status crashed sqlite binding
   (ProgrammingError); huge titles stored unbounded.
2. Bogus task/subtask statuses stored; progress `9999`/`"50"`
   stored, NaN crashed NOT NULL.
3. Orphan subtasks/events for nonexistent tasks were created.
4. Garbage ids/owners/limits crashed reads (`limit=NaN` datatype
   mismatch, `limit=-1` meant unlimited).
5. Legacy garbage rows (unknown status, blob title, inf/text
   epochs) rode back raw into gateway JSON.

## Fix

New single authority `src/common/squad_value.py` (text/owner/epoch
judgement delegates to `member_value`): bounded title/kind/detail/
message, task/subtask status vocabularies, progress only real int
0..100, limit clamped 1..200, optional approval/run ids judged.
Store writes refuse garbage with neutral ValueError (no echo),
parent task must exist for subtasks/events, garbage reads are a
clean miss, legacy garbage rows are skipped or cleaned fail-closed
(progress/detail/ids/epochs read safe defaults). Legacy rows are
never rewritten; deleting stored bad rows awaits Hughes approval.

## Verification

- Guards `tests/test_squad_check_20261227.py`: red 5 -> green 5.
- Regression squad+member+team guards passed; orch-retire reds are
  the known `--noconftest` missing `error_types` environment
  (terminal state is CI).
- Unverified: CI terminal, full conftest suite, resident old tree,
  Windows real machine.
