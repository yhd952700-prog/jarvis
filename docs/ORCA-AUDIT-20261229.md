# Orca audit 2026-12-29

Object: stablyai/orca, MIT License Copyright (c) 2026 Lovecast Inc.
(LICENSE text verified), ~221k stars snapshot 2026-12-29, agent IDE:
fleet of coding bots, one git worktree per task, chat/terminal same
context, orchestration split, remote SSH/cloud VM per worktree,
mobile needs-you ping, diff line annotation feedback. Static audit
only (README/LICENSE plain text); clone temp, not run.

## Three piles
- Already stronger: approval gates/permission centre, Space
  isolation, long-term memory, dispatch claim judgement, verify
  loop; Orca hosts other CLIs, no own model/approval authority.
- Missing, learned: fleet/worktree admission judgement —
  `src/common/fleet_value.py` sole authority: one task one
  worktree unique both ways, garbage/relative/traversal rejected,
  fleet cap admit only on exact counts below cap, unknown count
  refused (never over-open). Guard red->green 4.
- Not learned: bring-your-own subscription CLI hosting as core,
  headless server default exposure, Electron whole shell,
  cloud VM per worktree default.
- Triggers: diff line annotation feedback loop, chat/terminal
  context-preserving switch, mobile needs-you escalation,
  bot folder SOUL/MEMORY intake from Slack/Linear/GitHub —
  register for companion/intake batches, not faked.

## Author mockery, point by point
1. "221k stars in 9 months, your CI still red" — open, ci-watch owns.
2. "One worktree per task is table stakes; you had no judgement
   authority for it" — repaid this batch (fleet_value).
3. "Fleet cap over-opened to 8 lines" — repaid: unknown count
   refused, cap exact.
4. "Mobile ping when agent needs you; yours waits" — trigger registered.
5. "Diff annotation sends feedback to the exact line" — trigger registered.

Unverified: CI terminal, full conftest, Windows real machine,
Orca runtime. Narrow regression labelled --noconftest:
guard+fleet+dispatch 11 passed / 4 baseline red (sidecar
unavailable, pre-existing, only new files in diff).
