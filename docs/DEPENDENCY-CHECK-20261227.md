# DEPENDENCY-CHECK 2026-12-27

Scope: dependency residual (skill dependency dual-engine
adapter envelope/build/unwrap/client/sidecar/judge + common
dependency_probe verdict shape). Probe contract adapters
(probe-check), TS judgement cores not redone. Stock bad
rows not rewritten/deleted (Hughes approved deletion with
backup+list in a CI-green round; this line deleted no data).

Defects (probe first): container space secret repr into IPC
envelope, huge space ride, unhashable method crash, unknown
method echo, bare-string params crash, secret params ride,
non-mapping response/error crash unwrap, container error
name/message repr echo, refusal params secret ride,
transport/sidecar exception raw echo, garbage envelope
touches sidecar, non-mapping outcome crash, judge bare
dict(params); common probe non-mapping verdict crash,
container action/source repr echo.

Fix: sole authority src/common/dependency_value.py
(judged_dependency_space/method/params,
dependency_error_parts, dependency_verdict_action)
delegating failure_value; adapter + probe wired
fail-closed, garbage zero sidecar touch, exceptions
type-name only, typed TS refusal keeps reason + judged
params, missing/garbage Space still MissingSpaceError.

Guards: tests/test_dependency_check_20261227.py red 4 ->
green 4. Regression guard+probe-check+skill-dependency+
dependency-probe-health: 13 passed, 7 failed sparse tree
missing sidecar/ pre-existing (--noconftest high-load
label, terminal by CI). Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows real machine, real account.
