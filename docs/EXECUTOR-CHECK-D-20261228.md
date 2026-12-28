# EXECUTOR-CHECK-D 20261228

Continuation d (executor c stopped twice, never done). Residual
shapes only; executor first batch/b judged faces not redone.
Judgement stays in the one authority
`src/common/executor_value.py`; namespace/reserved delegates to
`principal_names`, Windows stems to `path_value`, shadow /
split-secret to `org_value`. No second tables.

## Defects proven by probe (temp dir only) and fixed

1. **Namespace/Windows/encoded identity**: `agent:alice`,
   `human/alice`, `agent.alice`, `CON`/`con.txt`, `alice:ads`,
   `alice::$DATA`, `alice%3aads`, trailing-dot ids rode beside
   the bare identity as a second executor/task. Now refused;
   `llama3:8b` / `read:docs` / café / Chinese / `agent-alice` /
   `console` keep. Dependency labels: `alice`/`ALICE` shadow
   duplicates are one row.
2. **Evil hooks**: an action property hook crashed `execute()`
   shape judgement; an evil `__eq__` object and float `0.0`
   read as the default timeout; an evil dict subclass crashed
   inputs judgement; `PATH`/`path`/fullwidth shadow input keys
   rode as three inputs; 50k input entries scanned unbounded;
   an evil str subclass `strip()` fabricated the error text.
   Now exact shapes, shadow-key refusal, entry cap.
3. **Numeric/datetime garbage**: `score_or_zero(10**400)` and
   `finite_float_or_none(10**400)` crashed the sole authority
   with OverflowError; `-0.0` rode non-canonical; duration
   counts unbounded; a year-5138 stamp read fresh. Now
   range-judged before conversion (score clamp contract kept),
   `-0.0` canonical, counts capped, future stamps past a
   seven-day skew read None.
4. **Secret/shadow text**: secret, separator-split secret
   (`s.k-<token>`, missed by whole-text compact check behind a
   benign prefix) and PUA shadow text rode error/result/name
   surfaces and cleaned mappings verbatim. Now token-masked
   with benign context kept; shadow text reads empty/None;
   café/Chinese/emoji keep.
5. **Status/artifact shadow**: fullwidth `ｆａｉｌｅｄ` status
   contradicted a success verdict beside it; PUA/secret/
   split-secret/ADS/Windows-stem/trailing-dot/percent-encoded
   traversal artifact paths rode as proof. Now NFKC-folded
   status reconciliation (custom statuses keep) and judged
   artifact components; café/Chinese paths keep.

## Verification

Guard `tests/test_executor_check_d_20261228.py` red 5 -> green 5.
Narrow regression executor d/first/b + execution guards
24 passed (`--noconftest`, high load; terminal state by CI).
Ruff F,E9 clean. Tests zero deleted.

## Residual / deployment notes

Stored bad rows read cleaned/refused, not rewritten or deleted
(Hughes approved deletion: backup + list + CI-green round).
Namespace/alias/encoded executor identities, shadow input keys
and shadow artifact paths now refuse; stored rows of that shape
read empty/refused. Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real account.
