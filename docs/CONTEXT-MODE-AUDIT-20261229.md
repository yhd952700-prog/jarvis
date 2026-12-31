# Context Mode audit (2026-12-29)

Queue item 86 (85 REA skipped per brief, security boundary).
mksglu/context-mode, about 4.5万 stars per queue snapshot.
Licence verified on the original LICENSE file: Elastic License
2.0 (ELv2), source-available, restricted — design only, no code
copied, nothing installed/run, no real account/model. External
sparse clone deleted after licence check. Trade is one job
Jarvis does, not singled out as core.

What it is: MCP server + editor hooks keeping bulky tool output
out of the coding agent's context window — work runs in a
subprocess, only stdout returns, full output indexed in local
SQLite FTS5 for later search; session snapshot survives
compaction. Headline claim ~98% of tool-output bytes kept out.

## Three piles

- Already stronger: approval gate / outbound always asks (its
  ctx_execute runs on the host as the user — Jarvis never grants
  that by default), Space isolation (its index is per-project,
  no Space/user boundary judgement), no default model, spend
  caps, telemetry default off (matches), tiered context load +
  compression fidelity judgements (OpenViking batch), memory
  provenance.
- Missing and worth learning (landed): tool-output admission
  judgement `context_value.judged_tool_output_admission/
  tool_output_may_enter_context` sole authority — raw output
  inlines only within 4096 chars; larger output enters only as
  "summary_only" when the original is indexed/retrievable
  (exact True) and the summary is within 2048 chars and at most
  a quarter of the raw size; garbage reads None, never
  truncated-as-complete.
- Not learning: ELv2 code, host-as-user code execution as a
  default surface, whole MCP/hook set as second tool authority,
  hosted Gateway subscription surface, stats that overstate
  savings (their own reviews flag this), Windows hang bug
  surface.

Register triggers: indexed-output search admission (Space-
scoped), session-snapshot priority-tier judgement, hook routing
enforcement judgement, savings-stats honesty judgement —
pending real tool-output wiring.

Mockery (60 methods, every completion, incl. working style):
法2人家真把工具输出挡在上下文外、会话从30分钟撑到3小时,
Jarvis判定本批还账、真工具输出接线没接主人日常仍欠;
法1约4.5万星装上就省上下文 vs CI红/真后端没接/Windows没验/
正式包没有/Release为零全欠; 干活方式: 主线派单对象写
queue-next靠工人自己查队列认领86, 审计判定journal堆山真
接线没通, ci-watch回报欠三天; 法23人家下载就跑Jarvis下载
点空气; 法29任一活抽查哪件都没真接通, 贸易不单列.
还账地图五批不算还.

Unverified: CI terminal, full conftest, real tool-output
wiring, Windows real machine, upstream runtime, Hughes目检.
