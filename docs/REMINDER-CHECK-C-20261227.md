# Reminder check c (2026-12-27)

Scope: dual-engine reminders CLI contract residual face
(`src/dual_engine/reminders_cli.py` envelope/build/unwrap/
client/sidecar/judge). First batch (gateway/store) and b
(reminder-time contract) and settings judgement not redone;
TS judgement core untouched. Probe first.

Defects fixed (judgement sole authority
`src/common/reminder_value.py`, delegating `failure_value`):
container/huge space stringified into IPC envelope;
unhashable method crashed, unknown method echoed raw;
bare-string params crashed, secret-named params rode IPC;
non-mapping response crashed unwrap, container error
name/message repr echoed, refusal params secret rode;
transport/sidecar exceptions echoed raw (secret included),
garbage envelope reached sidecar construction, non-mapping
outcome crashed. All judged fail-closed, garbage envelope
zero sidecar touch, typed TS refusal unchanged.

Guard `tests/test_reminder_check_c_20261227.py` red 4 ->
green 4; regression reminder-b + dual reminders-cli
8 passed (`--noconftest` labelled, final state CI).
Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
true sidecar judgement, Windows, true account. Stored bad
rows not rewritten/deleted (Hughes approved deletion:
backup + list + CI-green round).
