# FAILURE-CHECK-C 2026-12-27

Scope: failure residual shadow/invisible/consistency shapes.
failure-check (model_failure contract + describe/retry) and
failure-check-b (summary records) not redone. Probe first,
temp dir only, all confirmed. Judgement stays sole authority
`src/common/failure_value.py`; token/shadow-field/split-secret
judgement delegates `audit_value`, params delegate
`log_value.judged_jsonable`.

## Defects fixed
1. Space shadow identity: fullwidth `global` was a second
   identity, homoglyph/filler/pure-punctuation rode as Space.
   Now canonical token judgement (fullwidth folds to one
   identity, homoglyph/filler/punct rejected, café/中文 kept).
2. Method shadow spelling: fullwidth method read absent,
   homoglyph could ride. Now canonical token then membership.
3. Text invisible/split-secret: separator-split secret, filler
   and bidi rode failure text and multiline prose. Now NFKC
   canonical, invisible shapes and split secrets read empty,
   café/★ kept.
4. Error/verdict/record shadow fields: fullwidth name/message/
   label/name were hidden (read neutral/empty); exact+shadow
   conflict silently took one side. Now shadow fields read the
   true value, conflict fails closed neutral/default.
5. Evil mapping hooks: verdict/record/rows ran subclass
   `get` hooks. Now exact-dict only via shadow-field judgement.
6. Params split-secret values rode nested; record rows were
   unbounded (200k). Now params scrubbed recursively, rows
   bounded scan 100000 / output 10000.

## Verification
Guard `tests/test_failure_check_c_20261227.py` red 6 -> green
6 passed. Narrow regression failure a/b/c 17 passed;
aggregate-c + savings-b passed within a mixed run whose
8 reds were sparse-tree sidecar-missing environment
(`sidecar entry not found`), `--noconftest` high-load label,
CI terminal governs. Ruff F,E9 clean. Premerge script not in
sparse tree, not run, stated honestly. Tests zero deletions.

## Residual / deployment
Stock bad rows read cleaned/rejected, never rewritten or
deleted here (Hughes-approved deletion needs backup + list +
CI-green round). Fullwidth Space/method/text now canonicalize
to one spelling; homoglyph/filler/pure-punct Space rejected.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
