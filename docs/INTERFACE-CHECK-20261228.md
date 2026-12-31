# Interface check 2026-12-28

WorldInterface / FilesystemAdapter identity and verdict faces.
Probe-proven in a temp dir before fixing; judgement now lives in
the single authority `src/common/interface_value.py`.

## Defects fixed

1. Shell delegate policy read the raw `_actor`: tampering it to
   garbage made an autonomous interface read ALLOW. It now goes
   through `_policy_allows` / `_judged_actor`.
2. Missing/garbage filesystem path wrote a file literally named
   `None` and read success. Path/content are judged exact and
   bounded before any side effect; bad content no longer creates
   directories before crashing.
3. `verify` rode garbage verdicts (`"yes"`, tampered `success`)
   and crashed on `None`. Exact `True` only; a tampered or
   crashing verifier fails closed.
4. Duplicate adapter registration (init list or
   `register_adapter`) silently replaced the bounded filesystem
   adapter; a fake `shell` adapter observed around the broker
   pipeline; garbage names (`../evil`) registered. Duplicate,
   reserved (`shell`) and garbage names now refuse.
5. An evil `str` subclass whose `__eq__` answers True validated
   as `shell.run`. Request adapter/action identity is exact-type
   judged; shell observe has no face (broker is the sole route).
6. Filesystem read was unbounded and list unbounded: read caps
   at 16 MiB, write content at 16M chars, list at 10000 entries.
7. A tampered non-callable authorize policy crashed the gate;
   it now fails closed.

## Verification

Guard `tests/test_interface_check_20261228.py` red 7 -> green 7.
Narrow regression (`--noconftest`, high load, CI is terminal):
world_interface + autonomous 18 passed / 1 failed (audit DB path
unset under `--noconftest`, baseline artefact, not this batch);
actor-check-b 6 passed; interface-stock38 1 failed (sparse tree
missing `frontend/src/generated/api-client.ts`, baseline).
Ruff F,E9 clean. No tests deleted.

## Deployment notes

Registering a duplicate/reserved/garbage adapter name now raises
`ValueError`. Filesystem reads over 16 MiB refuse. Stock bad rows
are not rewritten or deleted here. Unverified: CI terminal
state, full conftest suite, resident old tree, Windows real
machine, real accounts.
