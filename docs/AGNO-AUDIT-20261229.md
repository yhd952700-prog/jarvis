# Agno audit (2026-12-29)

Queue note: dispatched object was assistant-ui (queue 76), but a
live claim for assistant-ui-audit already existed (running, fresh
heartbeat, worktree present), so per dispatch-guard rc2 this line
yielded and audited the next unaudited queue item, 77 Agno
(~4.3万 stars queue snapshot, agent framework).

Licence verified from public repo README: Apache-2.0 ("Agno is
distributed under the Apache 2.0 license"), code may be used with
attribution retained. This batch learned design only, copied no
code, installed/ran nothing, touched no real account. Trade is
one job Jarvis does, not singled out as core.

## Three piles

- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model, spend caps, telemetry default off
  (Agno sends a telemetry event per agent by default, opt-out via
  AGNO_TELEMETRY=false; Jarvis refuses by default), memory
  provenance, human-interrupt resume judgement (CopilotKit batch).
- Missing and worth learning (landed): learning-transfer
  judgement. Agno persists user profiles/memories across sessions
  and transfers learned knowledge across users; Jarvis had no sole
  authority naming what may cross a Space/user boundary. Landed
  `learning_value.judged_learning_transfer/learning_may_transfer`:
  user profile/user memory/session fact never cross, general
  learned knowledge crosses only with explicit owner approval +
  de-identification + provenance, garbage reads None and never
  transfers.
- Not learning: whole SDK/AgentOS as a second agent authority,
  hosted control plane default, telemetry default on, cross-user
  learning as a silent default, 100+ toolkit catalogue wholesale.
- Registered triggers: team routing-mode judgement, workflow
  loop/branch bound judgement, durable-run replay judgement,
  session resume identity judgement -- pending real agent wiring.

## Mockery (60 methods, every completion)

Method 2: theirs runs agents/teams/workflows as durable services
with memory and knowledge today; Jarvis landed one transfer
judgement, real learning loop not connected to Hughes's daily
use -- judgement repaid, real wiring owed. Method 1: ~4.3万 stars
real releases vs CI red / real backend not connected / Windows
unverified / no formal package / Release zero -- all owed.
Method 23: theirs pip-installs and runs; Jarvis download is air.
Method 25: theirs phones home per agent by default; Jarvis
stance is stronger and still has no package to ship -- mockery
stands either way.

## Verification

Guard red first (ModuleNotFoundError), then green 4 passed;
narrow regression agno+copilotkit 8 passed (--noconftest labelled,
terminal state by CI); ruff F,E9 clean. Unverified: CI terminal,
full conftest, real learning/memory wiring, Windows real machine,
their runtime, Hughes visual check.
