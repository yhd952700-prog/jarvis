# AUTOMATION-CHECK-20261226

Scope: automation faces not covered by action/session-check —
confirmation broker, four-gate verdict adaptation, emergency
stop hotkey registration, audit replay, gateway owner/outcome
reads. Sole authority `src/common/automation_value.py`
(delegates label/step/flag to `action_value`).

True defects fixed (probe first):
- Gate/checker verdict "false" bool()-read as open gate;
  garbage metadata crashed evaluate.
- Hotkey registrar "false" fake-registered; bare-string hotkeys
  iterated per character; container keys repr-rode.
- Tickets issued for bool/float steps, repr session/fingerprint
  identities and repr previews; garbage consume crashed.
- Garbage audit rows crashed replay; chain_verified "false"
  read verified; container reversibility/params rode through.
- Gateway is_root "false" read owner; outcome ok "false" read
  success; garbage decided_at/inputs crashed or repr-executed.

Residual: stored bad ticket/audit rows cleaned read-side, not
rewritten (deletion needs Hughes approval). Unverified: CI
terminal, full conftest, resident old tree, Windows real
machine/hotkey.
