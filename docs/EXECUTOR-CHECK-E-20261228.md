# EXECUTOR-CHECK-E 20261228

Continuation e (stale claim takeover: occupied 03:24Z with no
worktree/journal for over 60 minutes, released superseded and
re-claimed under the same key). Residual shapes only; executor
first batch/b/d and verifier a/b judged faces not redone.
Judgement stays in the one authority
`src/common/executor_value.py`; decoding delegates to
`protocol_value`, entity judgement to `grant_value`, filler set
to `principal_names`. No second tables. 24-house mockery stays
on per Hughes until it flips to awe at how hard we are on
Jarvis.

## Defects proven by probe (temp dir only) and fixed

1. **Injection-separator identity**: `alice;bob` / `alice|bob` /
   comma / `?` / `#` rode as a second executor/task identity
   beside the bare name. Now refused; `AT&T` / `llama3:8b` /
   `read:docs` / `mary-ann` / café / `alice.bob` / `a=b` keep.
2. **Encoded vocabulary phantom**: `L&#49;` scope,
   `parall&#101;l` plan mode and `compl&#101;ted` status read
   unknown/default, and encoded `network&#95;bus` read as a
   not-listed capability so a hard side effect ran
   unjournalled. Now decoded (entity/percent/escape/QP,
   filler folded, case preserved) and read as the true word;
   garbage still refuses / fails closed.
3. **Status contradiction**: encoded/filler/variant
   `f&#97;iled` / `fail=65d` / `failed。` beside a success
   verdict (and encoded executed beside failure) left two
   opposite answers. Now reconciled to the judged verdict;
   custom statuses keep.
4. **Variant artifact traversal**: `..⁄evil`, `。。/evil`,
   `..／evil`, double-encoded `%252e%252e%252fevil` and entity
   filenames rode as artifact proof. Now refused; café /
   Chinese / `a=b` / `100%` paths keep.
5. **Encoded shadow input keys**: `PATH` beside `P&#65;TH` /
   `=50ATH` rode as two inputs; filler keys rode as a second
   spelling. Now decoded shadow-duplicate and filler keys
   refuse.
6. **Garbage prefix hiding**: 10001 garbage keys hid the
   claimed artifact (read as no claim, verified SUCCESS) and
   the reserved content criterion (whole dict read as zero
   criteria). Now wide scan to 100000, reserved keys always
   collected, unscanned remainder reads invalid, never
   no-claim / zero criteria. Dependency lists scan bounded.
7. **Crash / ancient / filler**: `mismatch_detail` crashed on
   a huge int (digit-limit ValueError); year-0001/1999 stamps
   read as real execution times; pure filler-glyph text read
   as a real result/error. Now fail-closed; benign Chinese /
   emoji text keeps.

## Verification

Guard `tests/test_executor_check_e_20261228.py` red 6 -> green 6.
Narrow regression executor e/d/first/b + execution b/first +
verifier b/first 46 passed (`--noconftest`, high load; terminal
state by CI). Ruff F,E9 clean. Premerge script not in sparse
tree, not run, stated honestly. Tests zero deleted.

## Residual / deployment notes

Stored bad rows read cleaned/refused, not rewritten or deleted
(Hughes approved deletion: backup + list + CI-green round).
Injection-separator executor identities, variant/double-encoded
artifact paths and encoded shadow input keys now refuse;
encoded scope/plan/status/capability spellings now read the
true word. Unverified: CI terminal state, full conftest,
resident old tree, Windows real machine, real account.
