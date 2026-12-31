# PRESET-CHECK-B 2026-12-27

Residual preset surface: dual-engine MCP preset adapter
(`src/dual_engine/mcp_preset.py` envelope/build/unwrap/
client/sidecar/judge). First batch (PRESET-CHECK-20261226)
judged subscription/MCP catalog/vendor surfaces; catalog
custom presets and the TS `mcp.presets` / `vendor.preset`
cores are not redone. Stock bad rows are not rewritten or
deleted (Hughes approved deletion; backup + list + CI-green
round, not done here).

## True defects (probe-proven) and fixes

Judgement extends the sole authority
`src/common/preset_value.py`
(`judged_preset_space/method/params`, `preset_error_parts`),
delegating to `failure_value`; params cleaning drops
secret-named keys, true typed facts survive.

1. Container space stringified (secret fields included)
   into the IPC envelope; a 100k-char space rode. Now only
   a bounded single token; garbage envelope reads
   `global_legacy`, garbage build Space still
   `MissingSpaceError`.
2. Unhashable method crashed `build_request`, unknown
   method echoed, bare-string params crashed, secret-named
   params rode into the request. Now all judged
   fail-closed, neutral errors, secret keys dropped.
3. Non-mapping response/error crashed `unwrap_response`;
   container error name/message rode repr into the raised
   error; refusal params kept secret keys. Now neutral
   judged parts; a true TS refusal stays typed with
   reason, params cleaned.
4. Transport/sidecar exceptions echoed raw text; a garbage
   envelope touched the sidecar; a non-mapping outcome
   crashed; `judge()` bare-`dict()`ed params. Now only the
   exception type name is kept, garbage envelopes touch
   the sidecar zero times, malformed outcomes fail closed,
   `judge()` params are judged the same way.

## Verification

- Guards `tests/test_preset_check_b_20261227.py` red 5 ->
  green 5.
- Regression preset guards + this batch green; dual
  mcp/vendor + mcp presets suites red in this sparse tree
  for missing `sidecar/` (pre-existing environment,
  `sidecar entry not found`), `--noconftest` high-load
  label; terminal state is CI.
- ruff F,E9 clean; premerge-gate recorded in journal.

Unverified: CI terminal, full conftest, resident old
tree, true sidecar judgement, Windows real machine,
real account.
