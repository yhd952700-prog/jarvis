# VALIDATION-CHECK 2026-12-26

Scope: Hermes text sanitizing (`src/integrations/hermes/text_sanitize.py`)
and host-command parameter validation / big-action classification
(`src/ai/host_command/validate.py`). Validator/schema/input-guard
checks were not redone; probes first proved each defect.
Sole authority: `src/common/validation_value.py`.
HTML sanitizing: nh3 absent in the local venv, fail-closed
`HtmlSanitizeError` proved; protocol-relative href behaviour
unverified here and not changed.

## True defects fixed
1. `enabled="false"` read truthy and bypassed the text-sanitize
   disable switch; `None` text silently returned `None`;
   bytes/int crashed inside regex. Now only True/False/None
   enabled and real text are accepted (TypeError otherwise).
2. Deep TAG stripping kept TAG chars inside sets, silently
   dropped a dict entry on post-strip key collision, and
   recursed to RecursionError on cycles. Now sets/frozensets
   are stripped, collisions and cycles raise ValueError.
3. Big-action classification missed path-qualified programs
   (`C:\...\del.exe`, `/bin/rm`, `C:\tools\pip.exe install`),
   shell wrappers (`cmd /c del`, `powershell -c Remove-Item`)
   and module installs (`python -m pip install`,
   `uv pip install`). Now basename + wrapper recursion +
   module-pip judgement.
4. Protected files inside allowed roots passed validation as
   `master.key.` (trailing dot) and `master.key:ads` (ADS);
   wildcard `master.*`/`*.key` only escalated to approval.
   Now Windows-aware protected judgement denies all three.
5. `rm --recursive` and `--force=true` needed no approval.
   Now long dangerous flags incl. `=value` forms escalate.

## Verification
Guards `tests/test_validation_check_guards.py` red 6 -> green 6;
regression hermes ports + shell-check (`--noconftest`, high load,
CI terminal is the proof). Residual: stored bad rows not
rewritten (deletion needs Hughes); base64/encoded-command
forms beyond existing rules unchanged.
