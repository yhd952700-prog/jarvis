# Output check 2026-12-27

Scope: task/tool output read-back in `src/ai/llm_support.py`
(`_output_text` / `_artifact_paths` / `_result_sources` /
`task_output_facts`). Structured-output plan faces already judged
(plan-check-c / structured-check) not redone. Probe first.

True defects fixed, judgement sole authority
`src/common/output_value.py`:
1. Raw dict JSON dump rode secret keys (`api_key`/nested `token`)
   into the summary. Secret-named keys now dropped at any depth.
2. Bool/negative `bytes` read as disk-verified size. Only exact
   int 0..2^63-1 counts; verified suffix only with `verified is True`.
3. Control-char / 100k-char paths rode verbatim; `../../etc/passwd`
   counted as artifact. Paths bounded single-line, `..` refused.
4. Garbage `success` (`"false"`/`0`/`1`/containers) counted as
   produced. Present success must be exactly True, else not produced.
   Scalar `0`/`False` not produced.
5. Evil dict subclass crashed with secret in exception; 2000-deep
   nesting RecursionError. Plain shapes only, depth capped.
6. Sources returned live dicts with secret fields, container /
   `javascript:` URLs accepted. Cleaned copies, http(s) only.

Guard red 6 -> green 6. Regression guard+summary guards+web
research passed within 66 passed; butler assignment failures are
pre-existing sparse-env (`json_repair` missing, stash-confirmed
same red, `--noconftest` labelled, CI terminal authoritative).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, true model/account.
