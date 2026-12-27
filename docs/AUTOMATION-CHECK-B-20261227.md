# AUTOMATION-CHECK-B-20261227

Scope: automation residual consumption faces — GateDecision
construction/read, build_automation_tools verdict + tool
arguments, session guard/ticket/result, emergency-stop
exception/tampered state, audit param keys/fingerprint.
Gate/observe TS verdict backfill, contracts and confirmation
broker bodies were already judged and not redone. Probes only
in a temp directory with a fake secret. Judgement sole
authority `src/common/automation_value.py`
(decision_open/clean_detail/clean_label).

True defects fixed (probe first):
- GateDecision allowed="false"/1/container, or any sub-gate
  closed/garbage, registered automation tools. Now direct
  construction and as_dict read fail-closed: allowed only
  with every sub-gate true True, a real BackendKind, human
  principal, a judged space and an exact-text reason. An
  injected gate returning a dict/None/raising registers zero.
- Tool arguments were str()-read: falsy garbage session ids
  (0/False/[]) closed *every* session, container backend/
  reason repr-rode secrets, _json default=str rode garbage.
  Now only an absent id closes all, garbage refuses, reasons
  clean/redact, payloads judged with secret masking.
- Session guard allowed="false" executed the action; garbage
  guard decisions/tickets crashed. Now only true True allows,
  garbage refuses with cleaned reason/message/detail, ticket
  tokens are judged identities, tampered result
  ok/status/action/error/detail/observation clean before
  audit/return, capability must name the planned action,
  registry/status read tampered state safely.
- Emergency-stop registrar/unregister/sidecar exception text
  rode secrets into attempts/reports; tampered
  _registration/_event crashed or faked state. Now exception
  text is redacted, garbage registration reads unregistered,
  garbage event reads stopped.
- Audit param *names* and non-hash fingerprints rode
  plaintext into the chain; evil str/mapping shapes crashed
  with secret-bearing cause chains. Now secret-shaped keys
  hash, only real sha256 fingerprints ride raw (others
  digest), exact shapes only, cause suppressed.

Validation: guard red 6 -> green 6; narrow regression
automation a/b + groundwork + estop + replay + trail + dual
gate 55 passed / 6 red, same 6 red on stash baseline
(sidecar-latch order in this combination, --noconftest
labelled); batch2 + guard 49 passed; ruff F,E9 clean.

Residual: stored bad rows cleaned read-side, not rewritten
or deleted (Hughes-approved deletion still needs backup +
list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine/hotkey,
true account.
