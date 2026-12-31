# PROBE-CHECK 2026-12-27

Scope: probe dual-engine contract adapters residual
(dependency_probe / pid_probe envelope/build/unwrap/client/
sidecar/judge). Desktop probe shapes (probe_value,
desktop-check), connectivity (fallback_value) and TS cores
not redone. Stock bad rows not rewritten/deleted (Hughes
approved deletion with backup+list in a CI-green round;
this line deleted no data).

Defects (probe first): container space secret repr into IPC
envelope, unhashable method crash, unknown method echo,
bare-string params crash, secret params ride, huge space
ride, non-mapping response/error crash unwrap, container
error name/message repr echo, transport/sidecar exception
raw echo, garbage envelope touches sidecar, non-mapping
outcome crash, judge bare dict(params).

Fix: judgement extended in sole authority
src/common/probe_value.py (judged_probe_space/method/params,
probe_error_parts) delegating failure_value; both adapters
wired fail-closed, garbage zero sidecar touch, exceptions
type-name only, typed TS refusal keeps reason + judged
params, missing/garbage Space still MissingSpaceError.

Guards: tests/test_probe_check_20261227.py red 6 -> green 6.
Regression dual dependency/pid + desktop-check: 7 passed,
6 failed sparse tree missing sidecar/ pre-existing
(--noconftest high-load label, terminal by CI).
Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows real machine, real account.
