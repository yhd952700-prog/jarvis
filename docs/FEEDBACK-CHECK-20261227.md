# Feedback check 20261227

Scope: evaluation-kernel feedback loop residual face
(`src/kernels/evaluation/__init__.py` evaluate / feedback entries /
history / apply / replan / stats). Score-check Feedback
model/service/repository, data_value dataset conversion, and
eval/metrics verdict faces were already judged and not redone.
Probes used temp dirs only.

True defects fixed (sole authority `src/common/feedback_value.py`):

1. `evaluate` crashed on non-dict intended/actual; container
   goal/task/correlation ids rode verbatim into results and
   feedback entries. Now exact dict inputs, ids judged exact
   bounded text (garbage goal id regenerates, garbage
   task/correlation read None/generated).
2. Per-criterion feedback messages embedded expected/actual
   reprs, so a secret dict rode into feedback history. Now
   `safe_value_summary`: bounded exact scalars only, containers
   and objects read as their type name.
3. Comparison counted bool as numeric 1 (full pass), ran evil
   `__eq__`/str-subclass hooks (crash + secret echo), and could
   produce NaN scores. Now exact-type structural comparison:
   bool only equals bool, finite numerics only, exact str/list/
   tuple/set/dict with bounds and depth cap, hooks never run,
   overall score finite-clamped to [0, 1].
4. Tampered criteria (threshold flipped to `"false"`, evil
   weights) crashed or silently changed verdicts. Criteria are
   re-judged at use; garbage refuses with a neutral ValueError.
   Criterion maps/names judged; bare-string `failed` still
   downgrades as one failed task, garbage containers do not
   fabricate a downgrade.
5. History getters: `limit=0` returned everything, negative
   limits sliced, string limits crashed, `unapplied_only="false"`
   filtered, garbage goal/type/status filters matched or
   crashed, and returned entries were live references callers
   could poison. Now judged limit/filters (garbage reads empty,
   only exact True filters unapplied), tampered rows skipped,
   judged copies out.
6. `apply_feedback` crashed on tampered rows and returned True
   on repeat, overwriting `applied_at`. Now id judged, tampered
   rows skipped, repeat apply is an honest False no-op.
   `approve_replan` only approves pending; execute lookup judged.
7. `FeedbackEntry`/`ReplanRequest` accepted garbage fields
   (`applied="false"`, container message, bare-string actions,
   bogus status). Construction is judged; exact string enum
   values normalize.
8. Feedback/replan history grew unbounded (evaluation history
   was capped at 1000). Both capped at 1000. Stats count judged
   rows only and no longer crash on tampered rows.

Existing evaluation tests that asserted live-alias mutation
visibility were updated to re-fetch judged copies, same
assertion strength.

Stock bad rows are skipped on read, never rewritten or deleted
here. Unverified: CI terminal state, full conftest suite,
resident old tree, Windows real machine, real accounts.
