# Conductor audit 2026-12-29

Object: conductor-oss/conductor (created at Netflix,
maintained by Orkes + community), queue ~33k stars,
HEAD 86ffb37. LICENSE original verified Apache-2.0;
direct code use allowed with attribution, this batch
learned design only, no code copied. Static audit of
public LICENSE/README via temporary sparse clone
(cleaned), no install, no run, no real account/server.
Trade is only one Jarvis function; this audit is
against the general task/approval + verification core.

It is: durable workflow/agent orchestration. Every
completed step is saved, so crash/deploy/weeks-long
wait resumes instead of restarting. Versioned
inspectable graph; retries/backoff/timeouts/
compensation are per-task settings; human approval,
timer or external signal waits hold no threads;
polyglot polling workers; pause/resume/retry/rerun/
restart/terminate any run; 14+ LLM providers, MCP,
human-in-the-loop; self-host Docker/JVM, Orkes
enterprise SaaS on top with API compatibility.

## Three piles
- Already stronger: approval gate/hard floor always
  on (their human task is one node type, Jarvis
  outbound/spend always asks), Space isolation, no
  default model (they bundle provider defaults),
  spend caps, memory provenance, telemetry default
  off, rejection never reads success.
- Missing, learned (landed): durable-resume
  judgement. Jarvis had retry policy but no resume
  authority -- a crashed run could rerun finished
  steps, double-run, or resume on a changed
  definition. `workflow_value.judged_workflow_resume/
  workflow_may_resume` sole authority: failed/paused/
  timed_out resumes at first incomplete step only on
  exact starting definition version; version mismatch
  refuse; terminal refuse; running refuse (no
  double-run); waiting_human/waiting_timer hold_wait
  (waits hold no worker, never resume early); garbage
  None never resumes.
- Not learning: whole Java engine as second workflow
  authority, Orkes SaaS/enterprise default surface,
  provider catalogue whole import, polling-worker
  fleet as default execution shape, compensation
  auto-run without approval.
- Trigger register: per-task compensation approval
  judgement, rerun-from-step input-edit judgement,
  sub-workflow version pinning judgement, wait-signal
  expiry judgement -- when real durable execution
  wiring lands.

## Mockery (60-method, no forbidden zone; trade is one function)
- [new-function] They have: crash/deploy/weeks wait
  resumes from saved step, real runs inspectable.
  Jarvis lacks: real durable execution wiring; resume
  judgement landed, engine still owed. Repaid when: a
  real Jarvis run is killed mid-task and resumes
  without rerunning finished steps, shown to Hughes.
- [old-millimetre] ~33k stars, Docker one command
  real server vs CI red / real backend not connected /
  Windows unverified / no formal package, Release
  zero -- still owed, anti-fan watching.
- [want] Owner wants: say it once, it finishes even
  across restarts. Jarvis fake-running still needs
  human watching -- owed.

## Verification
Guard red first (ImportError) then green; narrow
regression labelled --noconftest, terminal state per
CI; ruff F,E9. Unverified: CI terminal, full
conftest, real durable engine/crash-resume, Windows
real machine, upstream runtime, Hughes visual check.
