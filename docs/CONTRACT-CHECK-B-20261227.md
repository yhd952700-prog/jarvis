# CONTRACT-CHECK-B 20261227

Scope: shared dual-engine contract本体 residual
(`src/dual_engine/contract.py`, the CoreContract calling
contract bound by ~20 core modules). Contract expiry ledger /
review (contract-check), per-core adapters (speech/daily/
report/... checks), planner/automation contracts not redone.
Probe first, true defects only.

True defects fixed (judgement extends sole authority
`src/common/contract_value.py`, delegating `failure_value`;
TS judgement order unchanged):
1. Container space_id str()-repr (secret fields included) rode
   the IPC envelope; hundred-thousand-char and multi-word
   spaces accepted. Now only a bounded single token; garbage
   envelope reads `global_legacy`, garbage build space stays
   `MissingSpaceError`.
2. Unhashable method crashed, unknown method echoed verbatim,
   bare-string params crashed, secret-named params rode the
   request. Now all judged fail-closed neutral, secret keys
   drop, None params read empty as before.
3. Non-mapping response crashed unwrap; container error
   name/message repr rode the raised error. Now neutral judged
   parts; true TS refusal stays typed with reason.
4. Transport/sidecar exceptions echoed raw text (secrets
   included), garbage envelopes reached the sidecar,
   non-mapping outcome crashed. Now type-name only, garbage
   zero sidecar touch, malformed outcome fail-closed; typed
   refusal mapping keeps judged reason/message.

Guards: tests/test_contract_check_b_20261227.py red 5 -> green 5.
Regression: guards + contract-check guards + 11 core-module
suites 70 passed; skill_draft 13 red = tools-venv missing
`frontmatter` module at import, pre-existing environment
(--noconftest high load, CI terminal unverified).
Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion; backup + list + CI-green round, not done
here). Unverified: CI terminal, full conftest, resident old
tree, real sidecar judgement, Windows real machine.
