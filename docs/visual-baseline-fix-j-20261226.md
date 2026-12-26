# Visual baseline fix batch J (2026-12-26, item 32)
Shape unchanged (three zones, menu entries, mobile companion).
- 32: one global unconnected state (left-top 连接本机后端
  entry); per-card copy keeps only the actionable consequence.
  NotConnectedState no longer stamps a bold 未连接后端 title on
  every card (tasks/artifacts/trash/knowledge/evidence now read
  e.g. 任务连接后显示。); terminal chip 连接后可用; right-zone
  permission/approval lines 权限未同步（连接后同步） /
  审批未同步（连接后同步） instead of stacking the global fact;
  built-in skill/tool cards one section note
  连接后端后可开关；现在只看本机内置目录。 with per-card chip
  未启用 (switch still disabled, no fake enabled); session/task
  surfaces drop the repeated prefix, keep the consequence.
  Toasts/errors on attempted actions keep the honest reason
  (actionable, not static noise).
Measured dual-end true-click (evidence fix-j-20261226/):
pageerror 0, overflow 0 both ends.
