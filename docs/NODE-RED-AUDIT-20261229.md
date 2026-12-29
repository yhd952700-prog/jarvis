# Node-RED audit (queue 126) — 2026-12-29

Object: node-red/node-red, low-code event-driven flow
orchestration, about 24k stars (queue snapshot). Licence
verified from public sources: Apache License 2.0, copyright
OpenJS Foundation and other contributors; community node
packages carry their own licences (SBOM item by item). Code
may be used directly with notices retained. This batch
learned design only, copied no code, installed/ran/cloned
nothing, touched no real account. Trade is only one job
Jarvis does, not a core.

## Three piles
- Already stronger: approval gate / external always asks,
  Space isolation, no default model, spend caps, telemetry
  off by default, localhost binding, task/approval and
  verify-deliver loop, event propagation judgement,
  Activepieces B15 registered (only one flow authority).
- Missing and worth learning (landed): flow deployment
  admission judgement `automation_value.judged_flow_deployment
  / flow_may_deploy`, sole authority — only registered node
  types deploy (wildcard refused), wires must land on real
  nodes, cycles refused, context stays in its Space,
  credentials never ride in flow JSON, dangerous nodes need
  approval, deploy mode named (full / modified_flows /
  modified_nodes), message size and rate bounded, garbage
  reads None and never deploys. Existing automation/flow
  judgements checked first, no dual write.
- Not learning: whole Node-RED as a second orchestration or
  console authority, editor publicly exposed, community
  nodes installed unpinned, function node arbitrary JS on by
  default, credentials exported with flows.
- Registered triggers: subflow versioning judgement, context
  persistence backend judgement, deployment rollback proof,
  pending real orchestration wiring.

## Verification
Guard red ImportError first, then green 5; narrow regression
node-red + huginn + zulip 14 passed (`--noconftest` labelled,
CI decides final state); ruff F,E9 clean. Blind draw seed 126:
self-loop wire refuse_cycle, rate 0 refuse_rate_unbounded,
modified_nodes deploy.
Seven hats self-mockery: a judgement brick, not orchestration;
paying customer will not pay for it; wild dog can see no real
flow runs for the owner yet. Promise: real backend estimate
2026-12-31 to 2027-01-02 stays on the wall, this batch does
not repay it.
Unverified: licence text word-for-word, CI final state, full
conftest, real orchestration wiring, Windows real machine,
upstream runtime, Hughes visual check.
