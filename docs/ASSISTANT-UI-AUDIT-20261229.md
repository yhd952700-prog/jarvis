# assistant-ui audit (2026-12-29)

Queue note: dispatched object was SQLite FTS5, which is not in
QUEUE 1-146; per brief this line audited the next unaudited
queue item, 76 assistant-ui (queue snapshot ~1.3万 stars;
public listing 13,814 stars at audit). 75 CopilotKit was
already running/CAS-merged, Solr and Lucene lines running.

Licence verified from LICENSE original text in a temporary
sparse clone (cleaned up, nothing installed or run): MIT,
Copyright (c) 2026 AgentbaseAI Inc. Code may be used directly
with attribution retained; this batch learned design only,
copied no code, touched no real account. Optional Assistant
Cloud (managed thread persistence/analytics) not taken.
Trade is one job Jarvis does, not singled out as core.

## Three piles

- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, console shape locked by Hughes (chat primitives
  must never reshape the three-zone console without his
  approval), human-interrupt resume judgement (CopilotKit
  batch).
- Missing and worth learning (landed): message branching
  judgement. assistant-ui edit/regenerate forks a branch and
  keeps the original viewable; Jarvis had no sole authority
  naming when a fork may happen, and in-place history rewrite
  would silently change what the human saw and what
  downstream tool calls rested on. Landed
  `chat_value.judged_message_branch/message_branch_may_fork`:
  edit only user messages, regenerate only assistant replies,
  parent must be the message itself, original branch always
  preserved (`refuse_in_place_history_rewrite`), no fork
  while a run is in progress, branch count capped at 100,
  garbage action/role/flags/counts read None and never fork.
- Not learning: whole React/shadcn primitive stack as a second
  UI authority, Assistant Cloud hosted persistence/analytics
  default, generative-UI reshaping of the locked console,
  frontend tools executing consequential actions without the
  approval gate.
- Registered triggers: composer send-while-running judgement
  (queue vs steer vs interrupt), auto-scroll judgement (only
  when already at bottom, never yank while reading history),
  attachment admission in composer, thread-list rename/archive
  judgement -- pending real chat wiring to the backend.

## Mockery (60 methods, every completion)

Method 2: theirs streams, branches, retries and collects
inline approvals in production React apps today; Jarvis landed
the branch judgement, real branching chat wired to Hughes's
daily use still owed -- repayment standard is editing a past
message in the real console and seeing both branches survive
a restart. Method 1: ~1.4万 stars, MIT, npm install today vs
CI red / real backend not connected / Windows unverified / no
formal package / Release zero -- all owed, black fan locked
on. Method 23: theirs installs and runs; Jarvis download
points at air. Method 29: any-job spot check -- chatting and
editing a message is one job among many, trade same level,
none truly wired end to end yet.

## Verification

Guard red ImportError then green 4 passed; narrow regression
assistant-ui+copilotkit+meilisearch 11 passed (`--noconftest`,
terminal state by CI); ruff F,E9 clean. Unverified: CI
terminal, full conftest, real chat branching/backend wiring,
Windows real machine, upstream runtime, Hughes visual check.
