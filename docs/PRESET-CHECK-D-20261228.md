# PRESET-CHECK-D 2026-12-28

Residual preset shapes (preset-check 20261226, b dual-engine
envelope, c exact/secret/unbounded not redone). Probes
temp-only proven first. Judgement stays sole authority
`src/common/preset_value.py`, delegating principal/path/grant
authorities. 24-house mockery stays on until they mock us as
变态真狠; repaid point: preset id second spelling, case-shadow
duplicates.

1. Namespace/reserved (`agent:alice`, `human/alice`,
   `agent.alice`), Windows alias (`CON`, `con.txt`, trailing
   dot, `CON:ads`) and percent-encoded (`alice%3aads`) preset
   ids rode beside the bare id. Now refused;
   `llama3:8b`/`chrome-devtools`/café keep.
2. MCP env case-shadow duplicates (`PATH`/`path`) both rode;
   Windows env is case-insensitive so one silently won. Now
   refused.
3. Subscription scopes case duplicates kept both, extra
   authorize params case duplicates both rode, percent-encoded
   reserved-ish key (`state%5f`) rode. Scopes dedupe
   case-folded, params refuse duplicates/encoded keys.
4. Supported providers case duplicates kept both; now deduped.
5. Custom preset namespace id, separator split-secret hint
   (`s.k-<token>`) and shadow duplicate keys (`id`/fullwidth
   `id`) crossed to the TS core. Now refused.

Guards `tests/test_preset_check_d_20261228.py` red 5 -> green 5.
Narrow regression preset guards a/b/c/d + mcp_presets 22 passed
/ 4 red env baseline (fastmcp missing, `--noconftest` high-load
label; CI terminal decides). Ruff F,E9 clean. Tests zero
deletion. Stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round). Deployment:
namespace/alias/encoded preset ids and case-shadow duplicates
now refused. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real account.
