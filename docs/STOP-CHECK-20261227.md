# Stop check (2026-12-27)

Scope: residual stop surfaces — desktop `stop_installed` /
`_candidate_ports` / `_still_listening`, team `stop_all`
emergency stop, tray poller `stop`, resident pump `stop`.
Cancel (cancel-check), turn interrupt, estop, timeout, signal,
watch/supervisor already judged, not redone. Probe first.

Defects (new sole authority `src/common/stop_value.py`):
1. `stop_installed` container/int/bytes root crashed `Path()` or
   rode as repr into the result; garbage timeout crashed the
   uninstall wait, inf hung it, bool read 1s. Now judged root
   (garbage stops nothing, neutral error), judged timeout
   [0,3600] with explicit 0 kept, psutil-missing error carries
   type name only.
2. Garbage psutil rows crashed matching mid-scan: str/bool pid
   coerced by `int()`, container exe, bare-string cmdline,
   non-text cmdline items repr-joined. Now judged pid/exe/cmdline,
   garbage rows skipped, real matches still stopped.
3. `_candidate_ports`: non-dict instance payload crashed,
   `port=true`/`99999` read as real ports, garbage matched rows
   crashed the --https scan. Now dict payload + true port
   [1,65535] + judged matched rows.
4. `_still_listening`: garbage connections crashed the proof.
   Now unjudgeable connection fails closed (ports reported busy,
   never proves stopped); judged LISTEN/ESTABLISHED unchanged.
5. Team `stop_all`: garbage task rows crashed emergency stop,
   container task_id rode as repr into cancelled/audit, garbage
   principal rode into audit. Now judged rows/task ids, garbage
   principal reads neutral root.
6. Tray poller `stop` override bypassed the mixin's judged stop:
   tampered `_stop`/`_thread` crashed shutdown. Resident pump
   `stop`: tampered `_task` crashed. Now both judge first.

Verification: guard red 6 then green 6 passed; desktop-stop
dual-engine 2 passed (8 with guards); team hardening + tray +
resident guards 30 passed (`--noconftest` high load, terminal
by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine uninstall stop, real psutil process scan
(local venv has no psutil; fake-proc tests cover matching).
Stored bad rows not rewritten (deletion needs Hughes approval).
