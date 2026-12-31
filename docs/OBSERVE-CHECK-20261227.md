# OBSERVE-CHECK 20261227

Scope: residual observability surfaces not covered by
observability/metrics/tracing/monitor checks:
`src/observability/boot_report.py` + `production.py` +
`death_report.py` (render/tail/sample/latest).
Probe first, defects reproduced before fixing. New sole shape
authority `src/common/observe_value.py` (labels delegate
`metrics_value`).

## True defects fixed

1. Boot path/key garbage rode or crashed: container path repr
   (with token fields) into display, `tail="x"` crashed,
   container/int key crashed fingerprint, container text crashed
   fold, non-exception `exc_text` echoed secret text, container
   `free_bytes` read the cwd volume. Now judged path/text/tail,
   garbage reads unset/none/empty/missing/None, no repr riding.
2. Boot port garbage fabricated bindable: `"9999"`/`True` read
   bindable, container host crashed `port_state`. Now real host
   text + real int port [1,65535], garbage False/occupied.
3. Degraded registry container fields rode repr into
   `/v1/startup`. Now bounded judged text.
4. Production garbage crashed or fabricated: non-mapping env
   crashed, garbage env values crashed posture/strip, garbage
   probe rows crashed `check_subsystems` (documented
   never-raises), `strict="false"` raised. Now env sanitised to
   text pairs, probe rows judged (bad row = unavailable),
   strict only real True.
5. Death report garbage crashed/rode: non-dict render crashed,
   container name/command/log-tail rode, container `lines`
   crashed tail, container sample path crashed, traversal name
   in `latest_report`. Now judged mapping/text lists, garbage
   reads neutral, traversal refused.

## Verification

Guards first red 5, then green 5 passed. Regression
boot+production+death+guards 71 passed, 2 failed + 10 errors
pre-existing (stash-verified same 2 red; HTTP errors are
`--noconftest` fixture absence, high-load label, CI terminal
decides). Ruff F,E9 clean.

Residual: stock bad rows cleaned on read, not rewritten
(deletion needs Hughes approval). Unverified: CI terminal,
full conftest, resident old tree, Windows real machine.
