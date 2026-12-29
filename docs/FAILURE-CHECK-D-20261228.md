# FAILURE-CHECK-D 2026-12-28

Failure residual new shapes; failure a/b/c judged surfaces not
redone. Probe temp-dir only, all confirmed before fixing.
Judgement stays in sole authority `src/common/failure_value.py`
(key identity decoding delegates to `protocol_value`, secret-key
segments to `log_value`). 24-house mockery stays on per Hughes
until it flips to 变态真狠; this batch repays encoded secret
keys, shadow duplicate params keys, and unbounded total params.

## Defects fixed

1. Encoded secret-named params keys (`api&lowbar;key`,
   `api%5fkey`, `access&#95;token`) rode their values; now the
   decoded identity is secret-judged too. `token_count` and
   `100% coverage` keep riding.
2. Encoded/shadow duplicate params keys (`a` beside `&#97;`,
   fullwidth `ａ` silently overwriting, `café`/`cafe`) rode as
   a second identity; later duplicate drops, strict fails
   closed. Case-only content keys (`Name`/`name`) both ride.
3. `-0.0` rode params; normalized to the one zero.
4. Total params had no budget: per-container caps only let
   10M ints ride (49MB, 17s probe). Now 200k total nodes /
   8M total text chars, traversal stops at exhaustion,
   strict fails closed.
5. Evil `methods` container `__contains__` hook admitted any
   method; only exact set/frozenset/list/tuple of exact
   strings judge now.
6. `failure_record_rows` scanned only 100k raw rows, so a
   garbage prefix hid the real row; scan now collects judged
   rows past garbage to the 10k output cap (1M scan bound),
   and row keys copy as exact plain strings (evil subclass
   hooks never run downstream; non-string keys drop).

## Verification

Guard `tests/test_failure_check_d_20261228.py` red 5 -> green 6;
failure a/b/c/d regression 23 passed (`--noconftest`, high
load, terminal state by CI); ruff F,E9 clean; premerge script
not in sparse tree, not run, stated honestly; tests zero
deletions.

Stock bad rows are not rewritten or deleted (Hughes approved
deletion with backup + list + CI-green round; not done here).
Deployment note: encoded secret-named keys drop, encoded/
shadow duplicate params keys drop (strict refuses), params
over the total budget truncate (strict refuses), non-string
record keys drop. Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real
accounts.
