# TASK-CHECK-E 2026-12-28

Residual task shapes (a-d judged faces not redone), probe in temp
dir first, all hit. Judgement stays in the sole authority
`src/common/task_value.py`, delegating namespace/reserved identity
to `principal_names`, Windows stems to `path_value`, colon/encoded
shadow and separator-split secret to `grant_value`. No second copy.

## Defects fixed
1. Namespace/alias task ids: `agent:alice`, `human/alice`,
   `agent.alice`, `CON`/`con.txt`, trailing dot, `CON:ads`,
   `alice::$DATA`, encoded `alice%3aads`, slash/traversal and
   leading-mark spellings rode task/run/space/assignee ids beside
   the bare id. Now refused; `llama3:8b`, email, café, Chinese,
   `console` ids keep.
2. Separator-split secret / leading mark in task text:
   `sk_-`/`sk@-`/`s@k-` spellings and a baseless combining mark
   rode title/error text. Now refused (split scan only where a
   long token could hide one, prose pays nothing).
3. Mapping secret values: exact and split secret strings rode
   judged rows verbatim, nested and in lists; namespace keys
   grouped beside bare identities; `-0.0` preserved. Now secret
   values drop, namespace keys drop, `-0.0` reads `0.0`.

## Verification
Guards `tests/test_task_check_e_guards.py` red 4 -> green 4.
Narrow regression task-check a-e: 27 passed (`--noconftest`,
high-load host, terminal state by CI). Ruff F,E9 clean.
Premerge script not in sparse tree, not run (honest).
Tests zero deletions.

Stock bad rows clean-only, not rewritten/deleted (Hughes-approved
deletion needs backup + list + CI-green round; not done here).
Task-table six destructive items NOT executed.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/sidecar.
Deploy note: namespace/alias/encoded task ids and separator-split
secret task text are refused from now; stock rows of those shapes
read empty/fallback.
