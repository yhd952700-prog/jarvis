# EXECUTION-CHECK-B 20261228

Scope: execution residual shapes -- Verifier verdict, PlanBuilder
mode/dependencies, make_action_id idempotency key, capability-list
shadow spellings. Execution-check first batch (ledger gate,
attribution, result text, Goal/Task/Plan shapes) and executor
a/b/d faces not redone. Judgement sole authority
`src/common/executor_value.py`; kernel consumes, no second copy.
24-house mockery stays open until they mock us as 变态真狠; this
batch repays: verification forged by evil equality, dependent
tasks silently parallelised, one ledger key shared by two tasks.

## True defects (probe-proven in temp dir first)

1. **Verifier match forged/crashed**: evil `__eq__` matched from
   either side, `True` matched `1` (and `False`/`0`), huge int
   crashed the tolerance check with OverflowError, garbage
   criteria crashed `verify()`, an evil dict subclass output
   forged SUCCESS 1.0 through `__contains__`/`__getitem__`.
   Now exact-shape judgement (`values_match`/`criteria_or_empty`),
   bool only matches bool, huge ints range-judge, fullwidth/case
   string spellings and numeric tolerance keep contract, output
   reads unbound / judged copy, mismatch details never carry raw
   container or secret values.
2. **Directory verified as written artifact**: file side-effect
   check used `os.path.exists` on an unjudged path and read the
   whole file unbounded for content compare; secret-shaped paths
   rode feedback. Now the artifact path authority judges, only a
   regular file proves, content read is bounded to expected+1,
   feedback is neutral.
3. **Plan mode shadow/garbage silently parallel**: `SEQUENTIAL`,
   fullwidth, trailing-space, bogus and container modes added no
   dependencies, so dependent tasks raced; rebuilds duplicated
   dependencies; auto-mode key matching missed case-shadow keys
   and ran evil dict hooks. Now `plan_mode_or_default` folds
   shadow spellings and garbage chains sequentially (fail-closed),
   dependencies dedupe, auto keys shadow-fold exact dicts only.
4. **make_action_id key collisions**: separator ambiguity
   (`a:b`+`c` == `a`+`b:c`) and every garbage goal/task pair
   collapsed to the empty pair's key, so one task replayed
   another's ledger result. Now length-prefixed judged parts
   (`action_id_key`, v2 digest input); distinct garbage stays
   distinct, same input stays stable.
5. **Capability case-shadow bypass + dotted-name refusal**:
   `NETWORK_BUS` read as no hard side effect (ledger gate let it
   run unjournalled) while fullwidth folded; conversely dotted
   registry names (`system.status`, `jarvis.file.read`,
   `admin.full`) were refused as principal namespaces and could
   never execute (baseline executor-d regression, idempotency
   suite red). Now `capability_label_or_none` judges capability
   names as registry ids (colon/slash namespace, placeholder,
   Windows/encoded/shadow/split-secret still refuse) and list
   membership case-folds.

## Verification

Guard `tests/test_execution_check_b_guards.py` red 6 -> green 7
(dotted-capability guard added after baseline regression found);
narrow regression execution/executor guard batches + Verifier/Plan
subset + action idempotency (`--noconftest`, high-load labelled,
terminal state by CI); ruff F,E9 clean; tests zero deletion (one
executor guard assertion updated配套: garbage action-id pair no
longer equals the empty pair).

Residual: stored bad rows cleaned on read, not rewritten/deleted
(Hughes approved deletion; backup + list + CI-green round).
Deployment: action ids change once (v2 digest) -- in-flight
retries across the upgrade mint a new id; garbage plan modes now
run sequentially; dotted capability names execute again.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
