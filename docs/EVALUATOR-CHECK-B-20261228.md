# Evaluator check-b 20261228

Scope: evaluator residual new shapes after evaluator-check
20261227 (`src/evaluation/human_eval.py` HumanEvaluationManager
+ `src/common/evaluator_value.py` sole authority).
Agreement/score/critique/reflect judged faces not redone.
Probes used temp dirs only. 24 opponents mockery stays on
per Hughes order until it flips to perverse awe.

True defects fixed (identity/labelled judgement delegates to
mascot/compliance/principal, sensitive keys to privacy,
shadow folding to retention; no copies):

1. Second identities rode ids: synonym/non-ASCII namespace
   (`account:alice` / `human<CJK>alice` / `tenant:alice`),
   leet-reserved (`nu11` / `gl0bal_legacy`), plain reserved
   (`null`), wrapped (`【alice】`), variant-separator
   (`alice•bob`), space-token (`teacher account:alice` /
   `team nu11`) and labelled (`bank_account-123456` /
   `my pin is 1234` / `magiclink<value>`) spellings posed as
   annotator/item/guideline/adjudicator ids beside the bare
   identity; a shadow annotator could submit a second time
   on one task. Labelled text rode comments/explanation/
   name/email. Now refused; `Alice Smith` / `read:docs` /
   `llama3:8b` / café / bare email / `docs/guide` and prose
   (`token count 5` / `bank account explained`) keep.
   Wrapped/leet status (`【active】` / `act1ve`) read phantom
   non-active; now reads the true word. The labelled scan
   sits behind a cheap stem gate: stem-free digit text
   (ISO timestamps) hung stats via delegated re-entry.
2. `item_data` sensitive/shadow keys and labelled values
   rode: `bank_account` / `pin_code` / `magic_link` /
   `credit_score` keys, nested `ssh_key`, `4uthor` / wrapped /
   namespace shadow keys beside `author`, labelled note
   values. Now dropped, first spelling wins;
   `author` / `token_count` / `country_code` / `null` keep.
3. Shadow criteria/ratings duplicated one judgement
   (`good` + `g00d` / wrapped good / `well-done` + `well done`);
   giant-int ratings/time/profile scores crashed `float()`
   before cap checks; `-0.0` rode. Now shadow duplicates
   refuse, giant ints fail closed, `-0.0` reads `0.0`;
   exact-duplicate criteria and plain labels (`credit
   score` / `null` / CJK) keep.
4. Returned tasks/guidelines were live references: callers
   poisoned stored `item_data` / criteria / metadata /
   status / examples beside the profile copy already judged.
   Now copies out. Tampered duplicate annotation rows
   inflated quality/consensus/agreement counts beside the
   one-submission gate; now one row per annotator, first
   wins. Duplicate gold silently overwrote; now keeps
   first judged row. Stats counted tampered gold/guideline
   rows; now judged rows only.
5. Terminal/inactive gates missing: inactive annotators
   submitted, adjudicated tasks accepted submit/assign and
   re-adjudication overwrote the adjudication. Now refused.

Guard: tests/test_evaluator_check_b_20261228.py red 5 ->
green 5; with evaluator-check 20261227 guard 11 passed
(--noconftest, high load labelled). Narrow regression:
human-eval deep manager + score-e + critique-d 14 passed
(agreement-a 5 red were sparse-tree missing sidecar;
after adding sidecar to the sparse checkout, agreement-a
5 passed). ruff F,E9 clean. Premerge script not in sparse
tree, not run, stated honestly. Tests zero deleted.

Residual: stock bad rows skipped on read, not rewritten or
deleted (Hughes approved deletion needs backup+list+
CI-green round; none deleted here). Deployment: above
spellings now refuse/drop, wrapped/leet status reads true,
duplicate gold keeps first. Unverified: CI terminal, full
conftest, resident old tree, Windows, real accounts.
