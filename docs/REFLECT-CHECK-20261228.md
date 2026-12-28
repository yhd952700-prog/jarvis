# reflect-check 20261228

Reflection journal/result faces judged beside the critique
face (score-check-b). Judgement stays in the sole authority
`src/common/score_value.py` (`delta_fields_judged` /
`entry_fields_judged` / `result_fields_judged`, secret shape
delegated through `critique_text_or_none`); no second copy.

## Defects (probe-proven, temp dir only)

1. `IterationDelta` echoed 999/NaN/inf changes, secret
   dimension keys/descriptions, bool/string/reversed
   iteration spans.
2. `ReflectionEntry` echoed secret entry_id/content/metadata,
   huge metadata, far-future/NaN timestamps; bare-string
   phase and non-critique critique crashed `to_dict`; evil
   critique `__bool__` hook crashed it too.
3. `ReflectionResult` echoed 999/NaN `final_score`, `'yes'`
   converged, negative/inf `total_time_ms`, garbage
   improvement/journal entries crashed `to_dict`.
4. Journal improvement metadata aliased the critique's
   suggestions list: tampering via metadata poisoned the
   critique itself.
5. `journal_by_phase('action')` matched by bare string;
   `journal_by_iteration` ran evil `__eq__` hooks.

## Fix

Construction and every read face re-judge; tampered fields
raise `ValueError` instead of passing/echoing/crashing with
hook errors. Metadata is a judged copy (scalar/text-list
values, bounded, non-secret). Timestamps beyond now+300s
refuse. `final_output` stays the caller's real output,
untouched. Lookups are exact-typed.

## Verification

Guard `tests/test_reflect_check_20261228.py` red 4 -> green 4;
score-b + reflect guards 9 passed; reasoning reflect/critique
subset 30 passed (`--noconftest`, high load, CI is terminal);
ruff F,E9 clean; premerge script absent from sparse tree,
not run, stated honestly; tests zero deleted.

Stock bad rows are not rewritten or deleted here. Unverified:
CI terminal state, full conftest suite, resident old tree,
Windows real machine, real-model evaluate.
