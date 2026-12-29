# CopilotKit audit (2026-12-29)

Queue note: dispatched object was Tantivy, which is not in QUEUE
1-146; per brief this line audited the next unaudited queue item,
75 CopilotKit (AG-UI generative UI / human-in-the-loop, ~3.9k
snapshot in queue, ~3.7-3.9万 stars in public listings).

Licence verified from public repo listings: MIT, code may be used
with attribution retained. This batch learned design only, copied
no code, installed/ran nothing, touched no real account. Trade is
one job Jarvis does, not singled out as core.

## Three piles

- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model, spend caps, telemetry default off,
  shape locked by Hughes (generative UI must never reshape the
  console without his approval).
- Missing and worth learning (landed): human-in-the-loop interrupt
  resume judgement. CopilotKit pauses the agent for a human
  confirm/edit/reject; Jarvis had no sole authority naming when a
  paused step may resume. Landed
  `interrupt_value.judged_interrupt_resume/interrupt_may_resume`:
  resume must answer the same interrupt id the human saw, timeout
  never auto-approves a consequential step, rejection always
  aborts, garbage decisions/flags read None and never resume.
- Not learning: whole React/Angular frontend stack as a second UI
  authority, Copilot Cloud hosted default, open-ended generative
  UI reshaping the locked console, shared-state sync replacing
  backend authority.
- Registered triggers: AG-UI event-shape judgement, generative
  component registry admission (registered types only, props
  schema), shared-state version/conflict judgement, frontend-tool
  consequential-action approval judgement -- pending real
  agent-to-UI wiring.

## Mockery (60 methods, every completion)

Method 2: theirs renders real components and pauses for human
approval in production apps today; Jarvis landed the resume
judgement, real generative UI / interrupt wiring to Hughes's
daily use still owed. Method 1: ~3.9万 stars, MIT, installable
today vs CI red / real backend not connected / Windows unverified
/ no formal package / Release zero -- all owed. Method 23: theirs
installs and runs; Jarvis download points at air.

## Verification

Guard red ImportError then green 4 passed; narrow regression
copilotkit+vespa+typesense+elasticsearch 16 passed
(`--noconftest`, terminal state by CI); ruff F,E9 clean.
Unverified: CI terminal, full conftest, real AG-UI wiring,
Windows real machine, upstream runtime, Hughes visual check.
