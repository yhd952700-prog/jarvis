# TRACKER-CHECK 2026-12-27

Scope: `LoginAttemptTracker` + `LoginAttempt` residual
(`src/security/authentication.py`). CostTracker (cost-check-c),
ExperimentTracker (mlops-check), tracking refs
(tracking-check) already judged, not redone. Probe first.

## Defects (probe-verified)
1. Fake success / lockout bypass: `success="false"` (truthy)
   read SUCCESS and never counted toward lockout.
2. Container user/ip crashed unhashable; container
   reason/method rode verbatim into AuthResult (secret repr).
3. Garbage config disabled lockout: inf/NaN/0/negative/bool/
   string max_attempts, negative/inf lockout_duration,
   NaN/negative/inf window (string max crashed comparison).
4. Tampered rows crashed checks/cleanup (container/NaN
   timestamp, garbage row); string-success rows miscounted;
   inf lockout permanent, container lockout crashed.

## Fix
New sole authority `src/common/tracker_value.py` (principal
delegates principal_names; epoch/text delegate session_value):
only real True is success, identity/IP/method/reason judged
(garbage user reads None, IP reads "unknown", method reads
PASSWORD, reason reads empty), config judged bounded or
ValueError, stored rows count only as real in-window failures,
lockouts only real finite future times. LoginAttempt judged
at construction. Stock bad rows cleaned on read/cleanup, not
rewritten or deleted.

## Verification
Guard `tests/test_tracker_check_20261227.py` red 16 -> green
17; regression TestLoginAttemptTracker 3 passed
(`--noconftest` sparse labelled, CI terminal authoritative);
ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account login.
