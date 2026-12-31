# AG-UI audit (2026-12-29)

Queue item 83. ag-ui-protocol/ag-ui, 24,099 stars, 92 releases,
HEAD 5bdb05c, 1.0 frozen spec. Licence verified on the public
repo page: MIT License, LICENSE file present; code may be used
with attribution retained. This batch learned design only,
copied no code, installed/ran nothing, touched no real account.
Trade is one job Jarvis does, not singled out as core.

## Three piles

- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model, spend caps, telemetry default
  off, locked console shape, human-interrupt resume judgement
  (CopilotKit batch).
- Missing and worth learning (landed): typed event-stream
  judgement `event_value.judged_agui_event/agui_event_may_emit`
  sole authority — exactly one terminal per run, nothing emits
  after RUN_FINISHED/RUN_ERROR, nothing outside an open run,
  text/tool content and end pair with an open id, STATE_DELTA
  only after STATE_SNAPSHOT, unknown event types refused never
  render-guessed, garbage reads None never emits.
- Not learning: whole SDK/integrations as second event
  authority, CopilotKit scaffolder default frontend, frontend
  tools executing major actions without approval, shared state
  replacing backend authority, custom/raw events bypassing
  redaction.

Register triggers: protocol version negotiation judgement,
resume/replay cursor judgement, subagent event attribution
judgement, multimodal input bounds, frontend-tool approval
judgement — pending real agent-UI wiring.

Mockery (60 methods, every completion): 法2人家 typed event
stream 真跑 any agent any app、1.0 frozen spec 92 releases,
Jarvis 判定本批还账、真 agent-界面接线没接主人日常仍欠;
法1 2.4万星 MIT 装上就能流 vs CI红/真后端没接/Windows没验/
正式包没有/Release为零全欠; 法23人家 pip/npm 装上真跑,
Jarvis下载点空气; 法29任一活抽查哪件都没真接通, 贸易不单列.
还账地图五批不算还.

Unverified: CI terminal, full conftest, real AG-UI wiring,
Windows real machine, upstream runtime, Hughes目检.
