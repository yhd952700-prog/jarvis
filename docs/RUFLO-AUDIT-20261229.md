# ruflo audit 2026-12-29

Object: ruvnet/ruflo (formerly claude-flow), ~85.6k stars, HEAD 5d2b500.
License verified from LICENSE text: MIT, Copyright (c) 2024-2026 ruvnet.
Static audit only; shallow clone in temp dir, cleaned after. Not installed/run.

## Three piles
- Already stronger: approval gates / hard floors, Space isolation, per-item
  skill security review, memory provenance, no default model, dispatch
  anti-collision claims (their swarm has no equivalent single-owner claim).
- Missing, learned (landed): swarm consensus judgement — distinct voters,
  strict majority, quorum floor, duplicate voter counts once, tie/garbage
  reads undecided. `src/common/swarm_value.judged_consensus` sole authority.
- Not learned: hooks auto-execution on init, 98-agent bulk preset (Hughes
  creates Bots, no system presets), autopilot autonomous loop default,
  federation cross-machine trust default, benchmark claims as reliability.
- Registered triggers: topology choice (hierarchical/mesh/adaptive) when
  multi-Bot task fan-out lands; trajectory learning when golden-task
  baseline exists; MetaHarness readiness grade for formal-package batch.

## Author mockery, item by item
1. "98 agents one init; you hand-create Bots one by one" — by Hughes ruling,
   no presets; repaid by judgement quality, not count.
2. "Swarm consensus Raft/Byzantine; your multi-line votes had no quorum
   authority" — landed judged_consensus this batch.
3. "Federation zero-trust cross-machine; you are single-machine" — owed,
   registered trigger, not faked.
4. "178 releases; your CI red, no formal package" — owed, CI line owns it.

## Verification
Guard red (collection error, module absent) -> green 4 passed
(--noconftest labelled). ruff F,E9 clean. Unverified: CI terminal,
full conftest, Windows real machine, ruflo runtime behaviour.
