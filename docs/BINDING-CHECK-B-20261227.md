# BINDING-CHECK-B 20261227

Scope: binding residual exact/secret/unbounded shapes in
`src/common/binding_value.py` (sole authority) and its pump
consumer `src/ai/pump_binding.py`. First batch (probation /
governance gate truthiness, container repr identity, pending
cache cap), skill binding/library, agent_bindings and probation
persistence judged faces not redone. Probes temp-dir only, fake
secrets, all hit before fix.

## True defects fixed

1. Secret-shaped / unsafe text rode every binding face:
   reason, bot id, goal text, result text, blocked_by, route,
   goal_id and approval slip all carried a secret-shaped value
   verbatim into executor/ledger/approval faces; goal/result
   bidi and lone surrogates, reason/id Cf format chars rode too.
   Now secret-shaped (session_value authority) and
   Cc/Cf/Cs/Zl/Zp text is refused/emptied at the authority;
   raw length is judged before any strip scan (huge padding
   refused, not scanned in).
2. Garbage `goal_id` silently read empty, losing the identity
   inflight/ledger faces key on. Present-but-garbage goal_id
   now refuses the item, like bot/owner ids.
3. Verdict conflict `allowed=True, allow=False` read allow.
   Conflicting faces now refuse the verdict (defer).
4. `completed` with garbage/empty/secret result text was a
   fake success. It now reads failed with a neutral error.
5. Usage counts never reconciled: fabricated aggregate
   in/out/calls rode into the monthly cap and budget record.
   Present-but-garbage counts, total != in+out, or tokens
   with zero calls now read all-zero usage.
6. Governance default face (`execution_blocked`) raising
   crashed the pump loop; control descriptor hooks exploded
   with their own text at build. Raising now defers as
   unavailable; descriptor hooks read neutral TypeError.
7. Executor exceptions propagated with their text (secret
   included) into reroute/ledger faces. They now return a
   judged neutral failed outcome (reroute semantics kept);
   log lines no longer carry exception text.
8. `bind_gateway_pump` property hooks exploded with their
   text, dict subclasses passed the exact-dict check, and a
   failing second assignment could half-bind. Stored fields
   only, dict subclasses refused, assignment failure restores.
9. Employee resolution checked `name`/`id` only: a queue item
   naming a probation Bot by its stable `employee_id`
   resolved to nobody and read legacy/promoted past the
   probation gate. Stored-field `name`/`employee_id`/`id`
   identity now matches (candidate property hooks never run);
   a record stored under the key naming somebody else defers
   instead of reading as absence; scan is islice-bounded.

## Verification

- Guard `tests/test_binding_check_b_20261227.py`: red 7 -> green 7.
- Narrow regression guard + first-batch binding guard:
  12 passed (`--noconftest`, high load; CI terminal governs).
- Resident pump + probation + governance S3 suites:
  47 passed / 3 red missing AUDIT_DB_PATH conftest env;
  probation rerun with temp AUDIT_DB_PATH: 12 passed / 1 red
  sparse-tree missing root `error_types` (pre-existing env).
- ruff F,E9 clean. Tests zero deletions.

Residual: stock bad rows read-cleaned/refused, not rewritten
or deleted (Hughes approved deletion; needs backup + list +
CI-green round, not done here). Unverified: CI terminal,
full conftest suite, resident old tree, Windows real machine,
real accounts.
