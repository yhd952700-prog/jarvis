# Vercel AI SDK audit (2026-12-29)

Queue 79, vercel/ai, ~28k stars (queue snapshot). Licence
Apache-2.0 (public sources; design learned, no code taken).
Static audit only: no install, no run, no real account/model.
Trade is one job Jarvis does, not singled out, not core.

## Three piles
- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model preselected, spend caps, telemetry
  default off, human-interrupt resume judgement (CopilotKit
  batch), message-branch judgement (assistant-ui batch).
- Missing, learned, landed: multi-step stop-condition judgement
  in `src/common/stream_value.py` sole authority
  (`judged_multistep_continue`/`multistep_may_continue`): absent
  stop condition reads `refuse_no_stop_condition` (the AI SDK
  default stops after the tool step with an empty answer), steps
  capped at 20, named-tool stop and natural stop and step-limit
  stop each named, garbage reads None and never continues.
- Not learned: whole TypeScript SDK as second model/stream
  authority, AI Gateway hosted default, provider catalogue
  wholesale, UI hooks replacing the locked console shape.
- Registered triggers: streaming tool-call partial-args
  judgement, prepareStep model/tool switching judgement,
  structured-output repair judgement, usage/cost per step
  judgement -- pending real streaming wiring.

## Mockery (60 methods, every completion)
Method 2: theirs streams tool loops in production apps today;
Jarvis judgement repaid this batch, real streaming wiring owed.
Method 1: Apache-2.0, installable, real releases vs CI red /
real backend not connected / Windows unverified / no formal
package / Release zero -- all owed, anti-fan locked on.
Method 23: theirs installs and runs; Jarvis download is air.
Method 29: streaming chat is one job among many, trade same
level, none truly connected yet.

## Verification
Guard red ImportError then green; narrow regression labelled
--noconftest, terminal state by CI. Unverified: CI terminal,
full conftest, real streaming/model, Windows real machine,
their runtime, Hughes visual check.
