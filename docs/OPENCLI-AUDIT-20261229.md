# OpenCLI audit 2026-12-29

Object: jackwener/OpenCLI, ~34k stars, created 2026-03-14, HEAD 7b34196.
Licence: LICENSE text verified Apache-2.0. Static audit only, temp clone
cleaned, never installed/run, no real Chrome/account operated.
Design learned, no upstream code copied, attribution in code comment.

## What it is
Any website as deterministic CLI: 170+ site adapters, browser
primitives through logged-in Chrome via Browser Bridge extension +
local daemon, agent skills, JSON command contract.

## Three piles
- Already stronger: approval gates, Space isolation, SSRF/egress and
  CDP-bind judgement, snapshot-ref staleness, domain-scoped secret
  fill, no default model.
- Missing, landed: agent command contract judgement
  `cli_value.judged_agent_result/agent_result_may_report` — exact ok
  bool, success needs data and exit 0, failure needs error
  code/message (hint optional) and nonzero exit, garbage never
  succeeds, mixed data+error refused.
- Not learned: logged-in profile as default surface, daemon/extension
  trust by localhost alone, eval/run-code arbitrary script, 170
  adapters bulk import without per-adapter review, sponsor proxy ads.
- Registered triggers: adapter check/test authoring loop, doctor
  connectivity diagnosis surface, paginated capability list
  (commands/total/nextOffset), session-scoped page isolation.

## Mockery repayment
1. "170 adapters, you have judgement layers" — contract landed,
   adapters still owed per-piece.
2. "JSON contract is basic" — landed this batch.
3. "34k stars in 9 months, CI red / no backend / no Windows /
   no formal package" — still owed, honestly.
