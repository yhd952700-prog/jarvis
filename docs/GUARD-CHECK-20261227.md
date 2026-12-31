# Guard check 2026-12-27

Scope: path_guard + redirect_guard residual shapes; csv_guard/
input_guard/redirect-check-b judged surfaces not redone.
Probe only temp dirs, guard tests/test_guard_check_20261227.py
red 4 -> green 4.

True defects fixed (sole authority src/common/guard_value.py):
1. Evil str path crashed guard, hook text (secret) echoed;
   evil root accepted; container/None root bare TypeError;
   empty root re-checked against cwd; 100k path accepted.
   Now exact bounded non-blank path/root only, neutral
   WorkspaceViolation, no echo.
2. Evil header/URL strings crashed redirect judgement;
   NUL-suffixed credential header read non-credential
   (cross-origin would keep it). Now exact bounded header
   (control folded to separator) / URL only.
3. Redirect flags "false"/1/container read as set; handler
   stored garbage flags. Now exact bool only in
   check_redirect, handler construction rejects garbage.

Validation: guard 4 passed; narrow regression guard+path
pilot+redirect b/sweep+origin 25 passed (--noconftest,
high load, terminal CI authoritative).
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real accounts.
