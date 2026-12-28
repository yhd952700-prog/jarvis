# APPROVAL-CHECK-E 2026-12-27

Scope: gateway approvals face (`src/gateway/approvals.py`) residual
shapes — reversibility presentation, special-kind/terminal decide
gates, Space gate, audit-trail projection, dispose bound checks.
Prior batches (center/gate/b2/c/d, decision/host, principal) not
redone. Probe first, temp-only; stock bad rows not rewritten/deleted.

True defects fixed (judgement in sole authority
`src/common/approval_value.py`: `row_field`, `exact_token_or_empty`,
`workflow_status_or_empty`, `presentation_text_or_empty`):
1. Explicit reversibility container/secret label/remedy/category
   str()-ified repr into the owner-facing card.
2. Explicit annotation downgraded known-danger categories
   (host_command labelled reversible/可撤销). Explicit may no
   longer downgrade a keyword-matched danger category; unknown
   category still respects annotation (existing contract).
3. Evil dict/str-subclass hooks crashed classify/audit projection
   and echoed secrets; non-dict rows crashed; targets unbounded.
4. Str-subclass `__str__` hid `ai_gate`/`host_command` kind and
   `approved` status behind `str(...)`, bypassing special-kind and
   terminal gates (root could decide). Present-but-garbage kind is
   now never decidable here; precheck 409.
5. Container/garbage space_id collapsed toward legacy empty scope;
   now denies members. Non-dict rows in filter/visible scan skip.
6. Audit projection inf/NaN timestamps rode to JSON; now judged
   epoch or None, events capped, evil rows never crash/ride.
7. Dispose bound checks (run/plan/owner/space/status) used str()
   shapes an evil subclass could hide behind; now exact judged.

Verification: guard red 6 -> green 6; reversibility suite included
16 passed; prior approval batches 27 passed (`--noconftest` high
load, CI terminal proof); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree, Windows,
real account approval. Residual: stock bad rows cleaned/skipped not
rewritten/deleted (Hughes approved deletion needs backup+list+
CI-green round).
