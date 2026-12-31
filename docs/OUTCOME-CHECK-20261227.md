# OUTCOME-CHECK 2026-12-27

Scope: dual-engine aggregate-result (outcome) contract residual
(envelope/build/unwrap/client/sidecar); episodic outcome and
quality outcome_or_none already judged, not redone; TS core untouched.

Defects (probe-proven): container space repr (secret included) and
100k space rode envelope; unhashable method TypeError, unknown
method echoed, bare-string params ValueError, secret params rode,
huge space rode; unwrap non-mapping AttributeError, container
error repr echoed; transport/sidecar exceptions echoed raw;
sidecar non-mapping outcome TypeError; garbage envelope rode IPC.

Fix: judged helpers in src/common/outcome_value.py delegating
failure_value (sole authority, no copy); aggregate_result
envelope/build/unwrap/client/sidecar fail-closed neutral, secret
params dropped, garbage envelope zero sidecar touch, typed TS
refusal still mapped.

Guard: tests/test_outcome_check_20261227.py red 4 -> green 4
(--noconftest, high load labelled; terminal state by CI).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, real sidecar, Windows.
