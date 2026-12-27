# CIRCUIT-CHECK-B 20261227

Scope: circuit residual surface — dual-engine circuit-value
adapter (envelope/build/unwrap/client/sidecar/judge).
Circuit body/config/state machine (circuit-check 20261226),
resilience async surface (resilience-check-b) and the TS
judgement core not redone. Probe first.

Defects fixed (judgement extended in sole authority
`src/common/circuit_value.py`, delegating `failure_value`):
1. Container space `str()` repr (secret included) entered the
   IPC envelope; a 100k-char space rode. Now only a bounded
   single token; garbage envelope reads `global_legacy`,
   garbage build space still `MissingSpaceError`.
2. Unhashable method crashed, unknown method echoed, bare-
   string params crashed, secret-key params rode IPC. Now all
   judged fail-closed, neutral errors, secret keys dropped.
3. Non-mapping response crashed unwrap; container error
   name/message repr rode; refusal params secret rode. Now
   neutral judged parts; true TS refusal stays typed with
   reason, params cleaned.
4. Transport/sidecar exception text (secret included) echoed,
   garbage envelope reached the sidecar, non-mapping outcome
   crashed. Now type name only, garbage zero sidecar touch,
   malformed outcome fail-closed; `judge()` params judged.

Verification: guards red 3 -> green 3 passed; dual-engine
circuit suite 3 passed (`--noconftest`, high load labelled,
terminal state by CI); circuit-check 20261226 collection
red is pre-existing missing `tenacity` in tools venv;
ruff F,E9 clean.

Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion needs backup + list + CI-green round;
this line deleted no data). Unverified: CI terminal, full
conftest, resident old tree, true sidecar judgement,
Windows real machine.
