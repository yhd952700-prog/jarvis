# AGGREGATE-CHECK 2026-12-27

Scope: dual-engine evaluation-aggregate contract residual
(envelope/build/unwrap/client/sidecar + judge input/verdict
shapes); outcome aggregate-result, metrics_registry and eval
MetricAggregator already judged, not redone; TS core untouched.

Defects (probe-proven): container space repr (secret included)
and 100k space rode envelope; unhashable method TypeError,
unknown method echoed, bare-string params ValueError, secret
params rode, huge space rode; unwrap non-mapping/container
error AttributeError or repr echoed; transport/sidecar
exceptions echoed raw; garbage envelope rode IPC (sidecar
touched), non-mapping outcome/request crashed; judge bare-string
values/tokens char-split, container token/name crashed or rode;
non-mapping/container verdict crashed decode or echoed.

Fix: judged helpers in src/common/aggregate_value.py delegating
failure_value (sole authority, no copy); evaluation_aggregate
envelope/build/unwrap/client/sidecar and judge inputs/verdicts
fail-closed neutral, secret params dropped, garbage envelope
zero sidecar touch, typed TS refusal still mapped, known typed
verdict error still surfaces its class.

Guard: tests/test_aggregate_check_20261227.py red 5 -> green 5;
regression aggregate+patrol+content guards 20 passed
(--noconftest, sparse/high-load labelled; terminal by CI).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, real sidecar, Windows.
