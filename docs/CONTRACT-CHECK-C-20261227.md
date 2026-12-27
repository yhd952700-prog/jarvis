# CONTRACT-CHECK-C 20261227

Scope: dual-engine contract expiry + contract review judgement
adapters (`src/dual_engine/contract_expiry.py`,
`contract_review_judgement.py`) envelope/build/unwrap/client/
sidecar/judge. Expiry ledger/review faces (contract-check),
shared CoreContract本体 (contract-check-b), review verdict
refill (risk-check) not redone. Probe first, temp dir only.

True defects fixed (judgement reuses sole authority
`src/common/contract_value.py` judged_contract_*/error_parts,
delegating failure_value; TS judgement order unchanged):
1. Container space str()-repr (secret) into IPC envelope,
   100k space accepted. Now bounded single token, garbage
   envelope reads global_legacy, garbage build Space refused.
2. Unhashable method crashed, unknown method echoed, bare
   params crashed, secret params rode request. Now judged
   fail-closed neutral, secret keys dropped.
3. Non-mapping response crashed unwrap, container error
   name/message repr rode, refusal secret params rode. Now
   neutral judged parts, true TS refusal typed with reason,
   index refill preserved.
4. Transport/sidecar exception raw text echoed, garbage
   envelope touched sidecar, non-mapping outcome crashed.
   Now type-name only, garbage zero sidecar touch, malformed
   outcome fail-closed.

Guards: tests/test_contract_check_c_20261227.py red 6 -> green 6.
Regression: guards + contract guards + b + dual expiry/review
24 passed (--noconftest high load, CI terminal unverified).
Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion; backup + list + CI-green round, not done
here). Unverified: CI terminal, full conftest, resident old
tree, real sidecar judgement, Windows real machine.
