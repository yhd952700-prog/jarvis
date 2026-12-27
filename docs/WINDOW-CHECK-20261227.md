# WINDOW-CHECK 2026-12-27

Scope: window-family dual-engine contract adapters residual
(windowing / window icon / no-window flags
envelope/build/unwrap/client/sidecar/judge) + common/windowing
verdict shapes. Breach-window already deadline-judged, Windows
OS shapes (windows_value) and TS cores not redone. Stock bad
rows not rewritten/deleted (Hughes approved deletion requires
backup + list + CI-green round; not done here).

Probe-proven defects, fixed via sole authority
`src/common/window_value.py` delegating `failure_value`:

1. Container space `str()` repr (secret included) into IPC
   envelope, huge space rode. Now bounded single token only;
   garbage envelope reads `global_legacy`.
2. Unhashable method crashed, unknown method echoed,
   bare-string params crashed, secret-named params rode IPC.
   Now all judged fail-closed neutral; missing/garbage Space
   still `MissingSpaceError`.
3. Non-mapping response/error crashed unwrap, container error
   name/message rode repr. Now neutral judged parts; a real TS
   refusal still typed with reason, params judged.
4. Transport/sidecar exception raw text (secret included)
   echoed, garbage envelope touched sidecar, non-mapping
   outcome crashed. Now type name only, garbage zero sidecar
   touch, malformed outcome fail-closed; `judge()` params
   judged the same way, no bare `dict()`.
5. common/windowing: non-mapping verdict crashed `.get`,
   container action/source and container size repr echoed.
   Now malformed verdict neutral TypeError, no value repr.

Verification: guard `tests/test_window_check_20261227.py`
red 10 -> green 10 passed; regression guard + speech-check +
breach-window + windowing equivalence 128 passed, 4 failed in
sparse tree (missing `src.evaluation` etc., pre-existing
environment, `--noconftest` high-load label, terminal state
by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows real machine.
