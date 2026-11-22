# 治理文书四 · 正式暂停与总紧急停止

> 定版规格第八节「正式暂停语义 + 总紧急停止」。机制实现在
> `src/ai/governance_control.py`（`GovernanceControl`），机主端点在
> `src/gateway/governance_control.py`（前缀 `/v1/governance/control`）。

## 正式暂停语义

- **暂停即停**：暂停（全部 / 单个 Bot / 单个任务）一旦落盘，常驻泵、
  派活队列、例程在执行前必查，查到暂停就不执行、不领活。
- **不得自行恢复**：Bot、例程、系统自己都不能把暂停改回运行；
  恢复只有一条路——机主显式下令（Owner-only 恢复端点，记审计）。
  非机主调用恢复会被拒绝并记一条 `resume_denied` 审计。
- **重启不失效**：暂停状态落在治理状态文件里，进程重启后照样有效，
  不会「重启一下就自己跑起来了」。

## 总紧急停止

- **一个入口**：`POST /v1/governance/control/emergency-stop`
  （Owner-only）一键置全局急停标志，泵停、派活停、例程停、Bot 任务停。
  此前分散在各处的多点停止口径自此收口到这一个入口。
- **语义对齐**：急停就是 S3-1 三停机条件里的第三条「人类主权事项」
  在全局的形态（`stop_kind=human_sovereign`），不另造一套平行语义。
- **状态如实**：状态面 `GET /v1/governance/control/status` 在急停时
  明示「已急停」，不粉饰。
- **解除须机主显式动作**：`POST /v1/governance/control/emergency-stop/clear`
  （Owner-only）；非机主解除被拒并记审计。急停期间工具白名单检查
  一律不放行。
- **全程审计**：触发、解除、被拒的解除尝试都记进审计链。

## 检查点（执行前必查）

| 执行面 | 检查点 |
|---|---|
| 常驻泵 | 网关默认绑定 gate 在试用期检查之前先查治理状态（`pump_binding.build_governance_gate`） |
| 派活队列 | `DispatchQueue.start_next` / `start_by_id` 领取前查治理状态 |
| 例程 | `RoutineRunner.run_once` 执行前查治理状态，拦停记一条 skipped 运行记录 |
