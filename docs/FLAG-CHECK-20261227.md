# Flag check 20261227

Scope: switch residual exact/secret/unbounded shapes.
flag-sweep (env_flag garbage/disabled, 13 ad-hoc switches,
host confirm stored false) and feature-check judged
surfaces not redone; probe temp only, all hit.

Defects fixed (sole authorities bool_value / env_parse):
1. Garbage default returned verbatim: parse_bool("garbage",
   "false") and env_flag(..., "false") read truthy ON.
   Only an exact True default reads True.
2. bool fact unbounded: huge word stripped/casefolded/
   hashed whole; surrogate crashed encode. Length first
   (256), encode guarded. Verdict exact dict/exact bool.
3. truthy_in str(value) ran evil __str__ hooks/container
   reprs; evil values container forged membership; huge
   word copied. Exact str/bounded/exact values only.
4. probe_value_ok: off/disabled/none/null read healthy;
   arbitrary objects read healthy. False-word set complete,
   exact containers keep empty-result contract.
5. failures_present: off/disabled/no fabricated failure;
   huge detail copied. False-text complete, length first.
6. Ad-hoc env opt-in word tables converged to env_flag
   (mcp adapter, model router enable+kill, simulated
   execution, golden gate enforce, remote backup export,
   trusted launch, startup profile); dead _truthy deleted.
   Internal JARVIS_ALLOW_NETWORK 1/0 protocol unchanged.

Guard tests/test_flag_check_20261227.py red 5 -> green 5;
narrow regression flag/bool sweeps + dual bool 17 passed,
checkpoint/integration-c/golden gates 30 passed
(--noconftest high load labelled, CI terminal).
Stored bad rows read-judged, not rewritten/deleted
(Hughes deletion batch: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
