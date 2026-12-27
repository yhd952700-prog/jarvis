# SUMMARY-CHECK-C 2026-12-27

Scope: residual dual-engine summary adapters connect-apps /
project / owner summary (envelope/build/unwrap/client/sidecar/
judge) + connect status/stamp/count helpers. Health, daily,
team and graph summary judged surfaces not redone. Probes were
temp-dir only with fake secret shapes; all three adapters hit.

True defects and fixes (judgement sole authority
`src/common/summary_value.py`, delegating `failure_value` /
`log_value.judged_jsonable`, no second copy):
1. Container space repr (secret included) into the IPC envelope,
   100k space rode. Now bounded single token, garbage reads
   `global_legacy`, garbage build Space refused.
2. Unhashable method crashed, unknown method echoed, bare-string
   params crashed, secret params rode, evil nested params crashed
   the cleaner throwing its secret. Now all judged fail-closed,
   secret keys dropped, subclass hooks never run.
3. Generic params cleaning truncated project facts: entries
   dicts nested past log depth 6 read None. Summary params now
   judge at depth 12 / 100k items explicitly, facts preserved.
4. Non-mapping response/error crashed unwrap, container error
   repr rode, refusal params rode secret. Now neutral judged
   parts, true TS refusal still typed with reason (incl.
   `python_error:KeyError`), params cleaned.
5. Transport/sidecar exceptions echoed raw, garbage envelope
   reached the sidecar, non-mapping outcome crashed. Now type
   name only, garbage zero sidecar touch, malformed fail-closed.
6. Connect helpers: huge/evil status rode whole, huge int stamp
   overflowed float() and crashed, counts bare-string/non-dict
   crashed and garbage/negative/duplicate counts rode. Now
   judged facts and counts in summary_value; malformed counts
   fail closed, never a fabricated count.

Guards: tests/test_summary_check_c_20261227.py red 6 -> green 7.
Narrow regression summary a/b/c + failure a/b + log + dual
connect/project/owner/daily 48 passed, dual team/graph summary
12 passed (`--noconftest`, high load labelled, CI terminal
authoritative); ruff F,E9 clean.

Residual: verdict backfill beyond connect counts (project
indices/order, owner window fields, connect totals) not judged
this batch. Stock bad rows not rewritten/deleted (Hughes
approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
true sidecar, Windows, true accounts.
