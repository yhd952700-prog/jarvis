# Quit check 2026-12-27

Residual quit surfaces judged fail-closed via sole authority
`src/common/quit_value.py` (flag judgement delegates to
`restart_value.judged_flag`). Exit/stop/cancel/interrupt/estop/
timeout/signal/watch/monitor/supervisor/halt/shutdown/restart/
reload covered surfaces not redone; probe first.

True defects fixed:
1. Desktop `_closing="false"` blocked `_quit` forever; garbage
   boot/stop threads, labels and stop-event crashed quit;
   container quit source rode into stop attribution. Only real
   True closing blocks, source is a bounded token, cleanup
   helpers never crash quit.
2. Garbage stop result crashed `_quit`/`_apply_stop_result`
   before tray/native/root destruction; `forced="false"` faked
   forced-stop wording and container/inf elapsed echoed in
   `_describe_stop`. Results cleaned to judged fields only.
3. Native window `_quitting="false"`/container allowed real
   close (orphan gateway). Only real True allows close.
4. Tray float menu id matched quit item; tampered menu rows
   crashed dispatch; garbage hwnd/thread crashed tray stop.
   Only true int ids dispatch, garbage rows skipped.

Guards `tests/test_quit_check_20261227.py` red 7 -> green 7;
regression quit+stop-attribution+tray 36 passed, desktop
system-layer stop/quit/tray/native subset 11 passed 4 skipped
(`--noconftest`, high load; terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).
