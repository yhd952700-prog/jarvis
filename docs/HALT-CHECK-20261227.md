# Halt check 2026-12-27

Residual shutdown surfaces judged fail-closed via sole authority
`src/common/halt_value.py`. Stop/cancel/interrupt/estop/timeout/
signal/watch/monitor/supervisor covered surfaces not redone;
probe first.

True defects fixed:
1. Export pool `_shutdown="false"` read as already halted (never
   halted, yet refused work); garbage workers/queue crashed halt.
   Only true True reads halted; true threads/queue only.
2. Ingest shutdown garbage executor crashed after state cleared.
   Only callable shutdown halts.
3. Durable runner negative/garbage active refused halt forever;
   garbage dbos crashed destroy. True int active (clamped 0),
   garbage unknown refuses halt fail-closed, callable destroy only.
4. Preview stop garbage registry crashed; garbage records popped
   as if halted. Registry judged dict; garbage records stay,
   never counted halted.
5. Tracing shutdown garbage apps registry crashed. Registry
   items judged, reset to WeakSet.

Guards `tests/test_halt_check_20261227.py` red 6 -> green 6;
regression preview/tracing/ingest guards 16 passed
(`--noconftest`, high load; terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).
