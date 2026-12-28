# FLAG-CHECK-C 20261227

Switch residual shadow shapes beyond flag-check / flag-check-b
(env truthy convergence, feature identity) and bool/feature
judged surfaces. Probe temp-only, all hit. Judgement sole
canonical word authority `env_parse.truthy_in` /
`bool_value.judged_bool_word`; word tables unchanged.
Secret/shell exact opt-ins intentional fail-closed, not widened.

## True defects fixed
1. Explicit opt-out/arm shadow ignored: `JARVIS_OS_KEYRING=false+ZWSP`
   (and fullwidth disabled) did not opt out of OS keyring;
   `JARVIS_EXECUTOR_FENCE=on+ZWSP` did not arm fence for
   non-listed actions. Now truthy_in.
2. Scheduler switches crashed on shadow spellings:
   `JARVIS_LOCAL_SCHEDULER=false+ZWSP` and
   `JARVIS_GATEWAY_SCHEDULER=fullwidth-false` raised ValueError
   echoing raw env; hosting production shadow read non-prod.
   Now canonical word, raw not echoed.
3. Posture shadow: strict `false+ZWSP` read unrecognized ->
   strict ON despite explicit disable (raw logged verbatim);
   `APP_ENV=production+ZWSP` read non-production. Now canonical,
   raw not logged; garbage strict still fail-closed ON.
4. Reminder OS notify default-on: `true+ZWSP` read disabled.
5. Research env_override inconsistency: shadow `false` overrode
   enabled() while env_override read False (UI switch looked
   effective). Now same canonical word.
6. Build-info NO_GIT: `1+ZWSP` ignored explicit git-fallback
   opt-out. Exact "1" table unchanged.
7. Remote startup mode: `tailscale+ZWSP` read unknown, so
   active/restart_required misreported bound mode.

## Verify
Guard `tests/test_flag_check_c_20261227.py` red 5 -> green 5.
Narrow regression flag/flag-b/bool-c/keyring 19 passed
(--noconftest, high load labelled; test_build_info collection
error sparse tree missing packaging/, CI terminal).
Ruff F,E9 clean. Tests zero deletions.
Stored bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real accounts.
