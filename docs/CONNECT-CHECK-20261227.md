# CONNECT-CHECK 2026-12-27

Scope: connectivity residual — dual-engine connectivity_status
adapter (envelope/build/unwrap/client/sidecar) + verdict
backfill in src/ai/connectivity (probe/cache/target).
connections_status adapter (connection-check), connection
center, oauth and summary verdicts not redone. Stock bad rows
not rewritten/deleted (Hughes approved deletion: backup +
list + CI-green round; this line deleted no data).

Probe-proven defects (temp dir only), fixed via sole authority
`src/common/connection_value.py` (delegates `failure_value`):

1. Container space repr (secret included) rode the IPC
   envelope; huge space rode. Garbage reads `global_legacy`
   in envelope, `MissingSpaceError` in build.
2. Unhashable method crashed, unknown method echoed,
   bare-string params crashed, secret-named params rode.
   All judged fail-closed, nothing echoes.
3. Non-mapping response crashed unwrap; container error
   name/message repr echoed. Judged error parts; true TS
   refusal stays typed with cleaned params.
4. Transport/sidecar exceptions echoed raw; garbage sidecar
   envelope reached the sidecar with secret; non-mapping
   outcome crashed. Type name only, garbage zero sidecar
   touch, malformed fail-closed.
5. Tampered probe verdict: `online="false"` rode truthy,
   container method/latency rode secret into the status
   response, extra keys rode, online inconsistent with the
   probe fact accepted, container error crashed unhashable.
   Only the TS core's exact shape consistent with facts sent.
6. `use_cache="false"` read cache-fresh; garbage port
   crashed `int()` echoing the value, garbage host_from
   accepted. Exact bool / exact integer-string port /
   host_from consistent with the host fact.

Verification: guards red 5 -> green 5 passed; narrow
regression connect+connection+dual connectivity/connections
18 passed (`--noconftest`, high-load label, terminal state
by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real accounts/network, Windows real machine.
