# GOAL-CHECK 2026-12-27

Scope: goal/task-graph residual (`src/ai/goal_task_graph.py`) +
agent-goal entry (`src/tasks/agent_goal.py`). Agent goal counting,
signal assess-goal and template goal-decomposition already judged,
not redone. Probe first; stock bad rows skipped/cleaned on read,
never rewritten or deleted (Hughes approved deletion only with
backup + list + CI-green round).

New sole authority `src/common/goal_value.py` (single-line text
delegates `profile_value`, nested cleaning `log_value.judged_jsonable`,
flags `restart_value.judged_flag`).

True defects fixed:
1. Container goal/task id/description rode verbatim (secret repr);
   garbage priority/status/metadata/NaN epochs accepted. Now judged,
   garbage id/description refused, rest fail closed; exact status
   text still accepted.
2. Bare-string `depends_on` character-split on load; task priority
   string/bool/NaN accepted. Now one dependency, true-int priority
   clamped 0..10.
3. `enable_observability="false"` enabled observability. Only real
   True enables.
4. Decomposition accepted unbounded duplicate/garbage LLM rows;
   provider exception text (secret) rode into raised error. Now
   rows judged/skipped, duplicate ids first-wins, capped at
   max_tasks_per_goal, all-garbage honest fallback, error type only.
5. Read faces crashed on tampered rows (container goal id, task
   type/status/deps). Now judged, garbage reads empty/general/pending.
6. `save_state` persisted secret metadata/result and NaN; one bogus
   stock status crashed whole `load_state`. Now cleaned on save,
   bad stock rows skipped on load, good rows cleaned.
7. agent_goal: container/oversized goal text str()-ified into a repr
   goal, `submit_to_queue="false"` submitted, garbage orchestrator
   result/usage/synthesis crashed or rode. Now judged/refused,
   counts true-int only, status vocabulary exact.

Verification: guards `tests/test_goal_check_guards.py` red 7 ->
green 7 passed (`--noconftest`, high load; CI terminal authoritative).
Regression goal_task_graph + s3_2_sig: 6 passed, 9 failed both
before and after (local tools-venv missing json_repair/croniter,
sparse tree; stash-verified pre-existing). Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree, Windows
real machine, real model decomposition.

## 续批 b (goal-check-b)
Scope: dual-engine goal-notify contract (`src/dual_engine/goal_notify.py`)
+ adapter (`src/tasks/goal_notify.py`) + kernel team_orchestrate goal
entry. Graph/agent_goal judged faces not redone. Probe first.
Defects: container/huge envelope space repr into IPC; container method
crash, bare params crash, secret params rode; unwrap non-mapping crash
+ error repr secret; transport/sidecar exception text rode, sidecar
outcome crash; adapter non-dict entry crash, container goal text and
verdict failed-count repr into user body, unbounded task/artifact
facts + huge state fact into IPC; kernel str(goal) repr goal,
bare-string member ids, exception text rode. Judgement extends sole
authority `goal_value` (delegates failure_value). Guards
`tests/test_goal_check_b_guards.py` red 6 -> green 6; regression
goal guards + dual-engine goal-notify 17 passed (`--noconftest`).
Stock bad rows not deleted. Unverified: CI terminal, full conftest,
resident old tree, Windows, real sidecar/model.

## 续批 c (goal-check-c)
Scope: owner goal snapshot (`src/gateway/owner.py` `_goals_snapshot`)
+ a3m goal faces (`_goal_bot_id`/`_find_bot`/`dispatch_bot`/
`pause_bot`/`collect_bot_result`). Graph/agent_goal/goal-notify
judged faces not redone. Probe first.
Defects: snapshot crashed whole-table on non-iterable `tasks`,
rode container goal/task/state/title/assignee reprs (secrets
included) to the owner page, character-split bare-string
assignees, unbounded goals/tasks/assignees; a3m str()-ified
container bot/goal/state ids (repr fake-matching in `_find_bot`),
crashed on non-dict goal/bot rows and garbage collect limit,
rode container result and dispatch/list exception text into
records/replies. Judgement extends sole authority `goal_value`
(label/title/rows/assignees/limit; result delegates
`judged_jsonable`). Snapshot capped 1000 goals/1000 tasks/100
assignees. Guards `tests/test_goal_check_c_guards.py` red 7 ->
green 7; regression goal guards a+b+c 20 passed
(`--noconftest`, high load; owner model test uncollectable in
sparse tree, missing tests.auth_fixture/conftest registry,
pre-existing). Stock bad rows not deleted. Unverified: CI
terminal, full conftest, resident old tree, Windows, real
account/Bot dispatch.

## goal-check-d 20261227
- Scope: goal_value authority residual exact/secret/unbounded; a graph/agent_goal, b goal-notify/kernel, c owner snapshot/a3m not redone. Probe temp-only first, all hit.
- Defects: secret-shaped id/label/task-type rode (judge_single_line alone), NFD/NFC identity split; goal_text evil subclass, bidi/CGJ/VS/surrogate/Zl text, garbage cap crash, astronomical cap widen; priority evil-eq crash; deps evil iter forged admin, secret/NFD dup; task_priority/count evil int hooks; epoch giant int float() crash, evil float forged; count_text Arabic-Indic digits rode, non-canonical; entry evil dict alias; rows evil iter/get, garbage cap crash; assignees evil dict/list, secret/NFD dup; title secret rode, garbage cap crash; limit garbage default/cap crash.
- Fix: sole authority src/common/goal_value.py (_judged_label secret+NFC, exact text/containers/ints, bounded caps, canonical count text, plain entry copy). Owner description secret-shaped content retained.
- Guards tests/test_goal_check_d_guards.py red 7 -> green 7; regression b+c+d 20 passed (--noconftest, high load; first-batch guards sparse-tree missing error_types, pre-existing). Ruff F,E9 clean.
- Unverified: CI terminal, full conftest, resident old tree, Windows, real account/model. Stock bad rows read-cleaned, not rewritten/deleted.
