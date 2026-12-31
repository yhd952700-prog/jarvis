# VALIDATOR-CHECK 2026-12-26

Scope: structured-output plan validator
(`src/ai/structured_output.py`, production caller llm_decomposer)
and provider structured-output parsing
(`src/ai/providers.py:apply_structured_output`). Pipeline
schema validators (schema-check) and tool-input schema
(tool-check) were not redone; probes first proved each defect.
Sole authority: `src/common/validator_value.py` (delegates
label/bounded judgement to `catalog_value`/`policy_value`, deep
copy to `crm_value`).

## True defects fixed
1. Text repr ride: list/dict/bool/int task name, capability,
   assign_to and description str()-ified (`"['evil']"`, `"True"`,
   `"1"`) and executed; newline/huge names rode. Now required
   fields are judged single-line bounded text, description
   bounded multiline, containers never repr.
2. depends_on: `True` read as index 1, negative/huge indexes,
   blank and duplicate entries rode. Now bare str/int is one
   entry, entries are labels or bounded true indexes, deduped.
3. inputs: shallow copy aliased the caller's nested dict, NaN/Inf
   and bytes rode, and nested `inputs.x.space_id` escaped the
   cross-Space check entirely. Now bounded JSON only, deep
   copied, scope fields judged/stripped at any depth.
4. Entry shapes: `max_tasks="x"` crashed with a bare ValueError,
   `True` read 1, 1.9 truncated; garbage expected_space_id
   repr-compared; a garbage `tasks` wrapper was silently skipped
   for `subtasks`; `classify_model(None)` read external and a
   same-named local class spoofed the mock label. All judged.
5. apply_structured_output: `True` passed integer, NaN passed
   number, garbage schema crashed AttributeError, garbage
   provider/text crashed or fake-passed, list payloads fell
   through. Now strict JSON (NaN/Infinity refused), object
   payload required, schema properties judged with known types,
   bool is never integer/number; failures return the documented
   raw_response/error dict, never a fake validated result.

Residual: stored bad rows are not rewritten (deleting data needs
Hughes approval); undeclared plan fields remain ignored by
design (model extra fields are harmless, scope fields excepted).
