# PIPELINE-CHECK 2026-12-27

Scope: `src/pipelines` base/builder residual shapes. CSV sink/source
shapes (csv-check) and transform/aggregation/validation/source/sink
bodies not redone. Judgement sole authority
`src/common/pipeline_value.py`, delegating text judgement to
`failure_value`.

Probe-proven defects, now fail-closed:

1. Container/huge pipeline and stage names rode (secret fields
   included) into repr/errors. Names now bounded real text or the
   default/class name; builder name syncs with the judged pipeline.
2. A failed `add_stage` left the node and partial edges registered;
   bare-string `after` char-split; unhashable node id crashed.
   All validation now happens before any mutation, refs must be a
   real list/tuple of judged ids, garbage stage refused.
3. `connect` duplicated edges and crashed on unhashable ids; now
   judged, deduped, self-connect refused, cycle rollback intact.
4. Non-callable hook accepted, unhashable hook name crashed; now
   judged, callback must be callable, fire/unregister garbage-safe,
   callback failures log type name only.
5. `error_count=False` read as fake success, negative count as
   neither success nor failure, string status accepted. Result
   shapes judged in `__post_init__`; garbage error count fails
   closed (never success).
6. Garbage `started_at` crashed `elapsed`; container
   metadata/variables/stage-history/warnings rode or crashed.
   Context shapes judged; mark/warn/variable writes judged.
7. Container error/encoding shapes crashed or echoed secrets;
   stage exceptions echoed raw text. Error text judged neutral,
   encoding refusal neutral, stage/run failures carry type name
   only (original kept as `original_error`/cause). One existing
   assertion updated to this contract (type name, no raw echo,
   original preserved), not deleted.
8. `from_stages` char-split a bare string; now list/tuple only.

Verification: guard `tests/test_pipeline_check_20261227.py` red 8
then green 8; regression pipelines + deep + csv-check + guard
240 passed (`--noconftest`, high-load labelled, CI terminal is
authority); ruff F,E9 clean.

Residual: stock bad rows not rewritten/deleted (Hughes-approved
deletion needs backup + list + CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, true accounts.
