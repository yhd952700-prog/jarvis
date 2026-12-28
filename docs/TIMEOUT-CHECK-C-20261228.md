# TIMEOUT-CHECK-C 20261228

Scope: timeout residual new shapes. First batch + b + sweep/sweep2
+ duration judged faces not redone. Probe temp-dir only, all hit.
Judgement stays with the sole authority
`src/common/timeout_value.py` (new `timeout_seconds_clamped`);
local copies delegate, none re-implemented. 24 opponents mockery
stays on until it flips to 变态真狠; this batch repays: evil/huge
local timeout copies, env inf/nan unbounded, stored-row crash,
startup child leak on garbage config.

## True defects fixed
1. Local copies gate/launch/restart/dual: evil float/int subclass
   hooks forged the wait, huge ints crashed `float()`, gate had
   no ceiling. Exact numeric + day ceiling (gate raises as
   shipped); launch/restart clamp contracts kept (3600 cap,
   0.1 floor); backoff 0/negative-clamp and restart stamps
   same shape fixed.
2. Audit integrity probe env: inf/1e308 deadline never aborted,
   nan/negative/0 removed the bound, shadow digits accepted.
   Garbage reads the shipped 300s bound, never no bound.
3. Workflow parallel branch: non-dict config crashed, inf/huge
   waited forever, nan read unbounded, bool read 1s, shadow
   digits accepted. Unset keeps 0 (branch nodes' own timeouts);
   present-but-garbage reads the day ceiling.
4. Local scheduler: stored-row text timeout crashed claiming
   for every job, inf hung the handler, env inf/nan/shadow
   passed `float()`. Row/execute judged with instance-default
   fallback; env fail-fast kept, judgement delegated.
5. Startup probe config: garbage crashed after the child was
   spawned (leaked process), inf hung deadline/request/
   shutdown. Timeouts judged before spawning; shipped floors
   and defaults kept.
6. Selfmod gate `_execute`: inf hung the gate, garbage crashed
   outside the fail-result path. Judged with limits/default
   300s, 1s floor kept. MCP HTTP probe: tampered config
   timeout read nan/negative or crashed; judged at use,
   5s probe cap kept.

## Verification
Guard `tests/test_timeout_check_c_20261228.py` red 6 -> green 6.
Narrow regression labelled in journal (`--noconftest`, high
load; terminal state is CI). Ruff F,E9 clean. Tests zero
deleted. Stock bad rows read-cleaned only, not rewritten or
deleted (Hughes approved deletion; backup + list + CI-green
round). Deployment: gate timeout over a day now refused;
audit probe env garbage/0/negative now reads 300s (no
unbounded opt-out); workflow present-but-garbage branch
timeout reads a day; scheduler env shadow/inf now fails fast.

Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real accounts.
