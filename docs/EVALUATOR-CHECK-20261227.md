# Evaluator check 20261227

Scope: human-evaluation manager residual face
(`src/evaluation/human_eval.py` HumanEvaluationManager
register/guidelines/create/assign/submit/gold/quality/
consensus/disagreements/adjudicate/agreement/stats).
Agreement verdicts (metrics-check-d), feedback loop
(feedback-check), score/feedback model (score-check), and
llm-eval verdicts were already judged and not redone.
Probes used temp dirs only.

True defects fixed (sole authority
`src/common/evaluator_value.py`, secret-key detection
delegates to `payload_value.secret_key`):

1. Duplicate annotator/guideline registration silently
   overwrote the stored row; container ids crashed unhashable;
   non-profile registration crashed; returned profiles were
   live references callers could poison. Now exact judged
   copies in/out, duplicates keep the first row, garbage
   raises a neutral ValueError, unhashable lookups read None.
2. `create_task` stored secret item_data verbatim, kept
   bare-string criteria as a string, accepted container
   item ids and garbage priority; `create_tasks` crashed on
   non-dict items. Now item data deep-cleaned (secret keys
   dropped at any depth), bare criteria is one criterion,
   ids/priority judged, bad bulk items skipped.
3. Ghost/unregistered annotators could submit NaN/inf/bool/
   container ratings, container comments, bare-string flags
   and negative time, repeatedly, inflating completion
   stats; consensus then crashed on NaN. Now registered
   annotators only, ratings finite exact numbers within the
   task criteria, one submission per annotator per task.
4. Infinite gold ratings produced inf deviation; container
   adjudication rode into task metadata verbatim. Now gold
   and adjudication judged, garbage refused neutrally.
5. Garbage auto-assign counts crashed; NaN disagreement
   threshold silently read empty; tampered task/annotation
   rows crashed stats/quality/consensus. Now counts/threshold
   judged, tampered rows skipped on read.

Guard: tests/test_evaluator_check_20261227.py red 5 -> green 6
(--noconftest, high load labelled). Narrow regression guard +
human-eval deep/model + feedback + score 30 passed;
evaluation-deep text-metrics 9 red are pre-existing sparse
sidecar environment (stash对照同红). ruff F,E9 clean.

Residual: stock bad rows skipped on read, not rewritten or
deleted (Hughes approved deletion needs backup+list+CI-green
round; none deleted here). Unverified: CI terminal, full
conftest, resident old tree, Windows, real accounts.
