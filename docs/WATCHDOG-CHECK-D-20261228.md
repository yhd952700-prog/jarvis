# WATCHDOG-CHECK-D 20261228

Scope: watchdog residual shadow/invisible/evil/consistency
shapes. watchdog first/c, watch a-c, pressure, reliability
judged surfaces not redone. Probe first (temp dir, fake values).
Judgement stays sole authority src/common/reliability_value.py,
identity/secret judgement delegated to approval authority.

## True defects fixed
1. Shadow component identities (agent:/human/ namespace,
   Cyrillic homoglyph, reserved null, Windows alias CON/
   con.txt, trailing dot, secret-shaped, bidi/invisible/
   enclosing-mark) rode beside the bare id, each with its
   own restart budget: gateway + homoglyph + namespace
   restarted three times in one round. Identity now judged
   (approval authority), invalid-id components never restart,
   duplicate ids deduped to one budget. cafe/Chinese keep.
2. Secret/bidi detail text and secret/shadow-duplicate counts
   keys rode the report and ops ledger verbatim. Detail now
   approval text judgement (secret reads empty); counts keys
   identity-judged, shadow duplicate refuses whole counts.
3. Evil subclass hooks crashed judgement (evil str strip,
   evil dict items, evil int comparison). Exact types only
   across identity/state/detail/clock/pid/counts/attrs.
4. Fullwidth state read unknown (down missed, no restart);
   now NFKC canonical. OTel attr -0.0 normalized, secret
   attr keys/values dropped, shadow duplicate keys deduped.

## Verification
Guard tests/test_watchdog_check_d_20261228.py red 4 -> green 4.
Narrow regression watchdog d/c/first + watch-c 33 passed,
reliability + tracing 12 passed (--noconftest under load;
CI terminal is the final word). Ruff F,E9 clean. Premerge
script not in tree, not run, stated honestly. Tests zero
deleted.

Residual: stored bad rows not rewritten or deleted (Hughes
approved deletion needs backup+list+CI green round, not done
here). Deployment: namespace/alias/reserved component ids
now refused (component skipped, never blind-restarted).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real scheduler/patrol in gateway.
