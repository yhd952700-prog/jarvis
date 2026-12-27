# SIZING-CHECK 2026-12-27

Sizing-estimate dual-engine contract residual shapes
(envelope/build/unwrap/client/sidecar) plus the benchmark
adapter estimate outcome decode. Byte caps (size-sweep),
benchmark l10k, sizing counts (eval_value) not redone; TS
core untouched; stock bad rows not rewritten/deleted
(Hughes approved deletion only with backup + list + CI-green
round; no data deleted here).

Probe-proven defects: container space secret repr into the
IPC envelope, 100k space rode, unhashable method crash,
unknown method echo, bare-string params crash, secret-named
params rode, non-mapping response/error crashed unwrap while
container error name/message rode repr, transport/sidecar
exceptions echoed raw, non-mapping sidecar outcome crashed,
estimate adapter crashed on non-mapping/missing-key verdict
while accepting negative projection numbers and a string
bottleneck flag read as False (hiding a bottleneck).

Fix: new sole authority `src/common/sizing_value.py`
(`judged_sizing_space/method/params`, `sizing_error_parts`
delegating `failure_value`, `judged_sizing_outcome` finite
non-negative numbers + real bool bottleneck); adapter and
benchmark outcome wired, typed TS refusal keeps reason,
garbage fails closed with zero sidecar touch, exceptions
keep only the type name, missing/garbage Space still
`MissingSpaceError`.

Guards `tests/test_sizing_check_20261227.py` red 4 -> green
4; regression guard + dual sizing-estimate + benchmarks
sizing 14 passed (`--noconftest` high-load label, CI
terminal is proof); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows.
