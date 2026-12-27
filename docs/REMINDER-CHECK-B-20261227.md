# Reminder check b (2026-12-27)

Scope: dual-engine reminder-time contract residual face
(`src/dual_engine/reminder_time.py` envelope/build/unwrap/client/
sidecar) + adapter outcome (`src/tasks/reminder_time.py`).
First batch (gateway/store creation/scheduling/fire/snooze) not
redone; TS judgement core untouched. Probe first.

Defects fixed (judgement in sole authority
`src/common/reminder_value.py`, delegating `failure_value`):
container/huge space stringified into IPC envelope; unhashable
method crashed, unknown method echoed; bare-string params
crashed, secret-named params rode IPC; non-mapping response
crashed unwrap, container error rode; transport/sidecar
exceptions echoed raw (secret included), garbage envelope
touched sidecar, non-mapping outcome crashed; adapter outcome
container title str()-repr into ReminderSpec, bool posed as
epoch, huge lead / evil repeat / hour 99 accepted. All judged
fail-closed, garbage envelope zero sidecar touch, typed TS
refusal (needs_clarification) unchanged.

Guard `tests/test_reminder_check_b_20261227.py` red 4 -> green 4
(`--noconftest` labelled, final state CI). First-batch guard
7 red in sparse tree: missing `src.reliability`, pre-existing
environment, unrelated. Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree, true
sidecar parse, Windows, true account. Stored bad rows not
rewritten/deleted (Hughes approved deletion: backup + list +
CI-green round).
