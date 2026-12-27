# TOOL-CHECK-B 2026-12-27

Scope: dual-engine tool judgement adapters residual surface
(datetime / deep_research / file / media / plugin / research /
builtin_wrapper envelope/build/unwrap/client/sidecar/judge).
Tool registry/base (TOOL-CHECK-20261226), memory_tool adapter
(already judged) and the TS judgement cores were not redone;
probes first proved each defect on all seven adapters. Sole
authority: `src/common/tool_value.py` `judged_tool_*` /
`tool_error_parts`, delegating `failure_value` (no second copy).

## True defects fixed
1. Container space `str()` repr (secret included) rode into the
   IPC envelope; 100k-char space accepted. Now only a bounded
   single token crosses, garbage envelope reads `global_legacy`,
   garbage build Space still `MissingSpaceError`.
2. Unhashable method crashed, unknown method echoed raw,
   bare-string params crashed, secret-named params rode into
   the request. Now all judged fail-closed with neutral errors,
   secret keys dropped, typed facts preserved.
3. Non-mapping response/error crashed unwrap; container error
   name/message repr rode into the raised error. Now neutral
   judged parts; a real TS refusal stays typed with reason,
   params cleaned.
4. Transport/sidecar exception raw text (secret included)
   echoed, garbage envelope reached the sidecar, non-mapping
   outcome crashed. Now only the exception type name crosses,
   garbage never reaches the sidecar, malformed outcome
   fails closed.

## Verification
Guards `tests/test_tool_check_b_guards.py` red 28 -> green 28;
regression tool-check guards + this batch 36 passed
(`--noconftest`, high load labelled, CI terminal governs);
ruff F,E9 clean. Full-conftest dual-tool regression OOM-killed
on this host, honestly unverified here.

## Residuals
- Stored bad rows are read-judged/skipped, not rewritten or
  deleted (Hughes approved deletion; backup + list + CI-green
  round, this line deleted no data).
- Unverified: CI terminal, full conftest, resident old tree,
  real sidecar judgement, Windows real machine, real accounts.
