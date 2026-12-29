# LangGraph audit 2026-12-29 (queue 146)

Object: langchain-ai/langgraph, about 46k stars (queue
snapshot), low-level state-graph runtime: nodes/edges over
shared state, per-thread checkpointing, interrupt() human
review with Command(resume=...), time-travel fork/replay.
Licence MIT (multi-source public verification; LICENSE
text not verified verbatim) — direct use allowed with
attribution. LangSmith / hosted deployment is commercial
and not taken. This batch learned design only: nothing
installed, run, cloned, or copied. Trade is one job among
many, not a core.

## Three piles
- Already stronger: approval gates/outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off, shape lock, durable workflow resume (Conductor),
  history replay resume (Temporal), flow revision (Kestra).
- Missing and worth learning (landed): interrupt-resume
  admission `workflow_value.judged_interrupt_resume /
  interrupt_resume_may_run`, sole authority — named Space,
  resume must name the exact pending interrupt, work
  before interrupt() must be idempotent because the node
  restarts from its first line on resume, recursion limit
  bounded at 1000, owner approval required, garbage reads
  None and never resumes.
- Not learning: whole LangGraph as a second agent runtime
  authority, hosted LangSmith deployment by default,
  in-memory checkpointer as production persistence,
  time-travel fork of live state without approval.
- Registered triggers: checkpoint store admission
  (SQLite/Postgres), state-channel reducer admission,
  fork-from-checkpoint admission, streaming event
  admission — when a real graph runtime is wired.

## Seven hats self-mockery + promise
Owner's eyes: today Hughes cannot pause a real Jarvis job
mid-node and resume it; this is a judgement, not a wire.
Opponent author: MIT runtime ships checkpoints and
interrupts to real users; Jarvis added one more verdict
function. Evidence judge: narrow tests only, CI terminal
unproven. One-year maintainer: another *_value judgement
to keep unique. Red team: mismatch/idempotency refusals
tested, real checkpoint store untested. Paying customer:
pays for resumed work, not verdicts. Wild dog: nothing
installed. Promise: real graph runtime wiring rechecked
with the real-backend cutover, estimate 2026-12-31 to
2027-01-02 on the wall unchanged; this batch repays
nothing. Blind draw: recursion 1000 resumes, 100000
refused, bool limit reads None, empty thread reads None.
