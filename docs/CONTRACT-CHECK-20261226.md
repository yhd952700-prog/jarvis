# CONTRACT-CHECK 20261226

Scope: contract expiry ledger + contract review residual shapes
(schema-check-b IPC/OpenAPI, planner-check planner contract and
automation action contracts not redone). Probe first.

True defects fixed (sole authority `src/common/contract_value.py`,
single-line delegates profile_value, timestamps memory_value;
TS judgement order unchanged):
1. Container space_id/title/counterparty str()-repr stored as
   identity/labels (token dict rode the ledger). Now space reads
   empty (TS space_missing), title empty (TS title_empty),
   counterparty refuses; labels single-line folded.
2. lead_days bool/float/string/huge coerced or stored unbounded.
   Now only a true int <=3650 (gateway bound); negative keeps TS
   lead_negative order. Stored garbage lead reads 0.
3. Stored garbage rows rode list/due/get/poll verbatim incl.
   extra token fields. Now whitelist clean read; poll
   notification uses cleaned fields; renew writes cleaned row.
4. Spoof __eq__ contract_id matched any row; container id/space
   matched by repr. Now judged str-only match.
5. Container path crashed TypeError; garbage date/today error
   messages echoed repr. Now ContractExpiryError, bounded label.
6. Review text/title containers/bytes str()-repr reviewed as
   contract text. Now ContractError; None keeps short-text gate;
   title single-line; text capped 2M chars, surrogates refused.

Guards: tests/test_contract_check_guards.py red 5 -> green 5.
Residual: stored bad rows not rewritten except renew's own row
(delete needs Hughes); CI terminal / full conftest unverified
(--noconftest high load).
