# Temporal audit 2026-12-29

Object: temporalio/temporal, ~25,339 stars, 186
releases, HEAD 3d5633b. License verified MIT (repo
license field + README License section); direct code
use allowed with attribution, this batch learned
design only, no code copied. Static audit of public
README/license, no install, no run, no real
cluster/account, no external clone.

It is: durable execution platform (Cadence fork).
Workflows replay recorded event history after worker
crash/deploy; activities (side effects) recorded once
never re-run; retries/timeouts/timers/signals/queries
built in; deterministic workflow code; continue-as-new
bounds history; server + SDKs, Temporal Cloud hosted.

## Three piles
- Already stronger: approval gate/hard floor (durable
  pause for approval, never auto-approve), Space
  isolation, no default model, spend caps, telemetry
  default off, local-first (theirs cluster/Cloud ops
  weight), rejection never reads success.
- Missing, learned (landed): durable-resume judgement.
  `workflow_value.judged_durable_resume/
  durable_resume_may_run` sole authority: resume only
  on contiguous history + pinned code version +
  recorded side effects; gap/unpinned/unrecorded
  refuse (guessing repeats real actions); pending
  approval waits; >10000 events continue_as_new;
  garbage None, never resumes.
- Not learning: whole Go cluster as second workflow
  authority, Temporal Cloud default, determinism
  discipline imposed on all Bot code, namespace ops
  surface whole import.
- Trigger register: activity heartbeat-timeout
  judgement, signal/query admission judgement,
  retry-policy cap judgement, workflow-id reuse
  policy judgement -- when real durable runner wiring
  lands.

## Mockery (60 methods, no forbidden zone; trade is
## one function)
- [method2 function] They have: crash a worker,
  workflow resumes mid-step, side effects not repeated,
  186 releases. Jarvis lacks: real durable runner
  wired; resume judgement landed, engine still owed.
  Repaid when: kill Jarvis mid-task, restart, task
  continues from recorded step with evidence.
- [method17 disaster] They survive deploys; Jarvis
  crash-restart recovery still a local counter in
  settings -- owed.
- [method1 millimetre] 25k stars real platform vs CI
  red / real backend not connected / Windows
  unverified / no formal package, Release zero --
  still owed, anti-fan watching.

## Verification
Guard red first (ImportError) then green 4; narrow
regression temporal+sherpa+xiaozhi 12 passed
--noconftest labelled, terminal state per CI; ruff
F,E9 clean. Unverified: CI terminal, full conftest,
real crash-resume, Windows real machine, upstream
runtime, Hughes visual check.
