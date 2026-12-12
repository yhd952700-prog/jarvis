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

## 总紧急停止（Hughes 2026-12-11 定版七项）

正式定义：急停时停止自主执行和工具调用，Owner 纯文本聊天可以继续。

1. **阻止新自主任务和工具调用**：已接线执行面（工具分发总入口
   `_execute_tool`、例程、常驻泵 gate、a2a 派活）在执行前查
   `execution_blocked()`，命中返回结构化 `blocked` / 延后 / 跳过，
   不执行。Owner 纯文本聊天生成不拦（语义定版，非缺口）。
2. **在途取消请求与确认**：已接线面的执行段登记在途操作
   （`register_inflight` / `track_inflight`）。急停触发时对可取消
   操作发取消请求并收集确认（`cancel_fn` 返回确认才算已停）；
   未确认的留在 pending 清单。
3. **不可取消显示「停止请求中」**：状态面三态
   `stop_state = running | stop_requested | stopped`。在途未确认
   停止期间只显示「停止请求中」，绝不提前显示已停止；在途排空
   才转 `stopped`。
4. **排队不自动恢复**：急停期间排队/延后任务不被领取执行
   （泵 gate 延后、例程记 skipped 不补跑、a2a `start_next` 返回
   空）；急停落盘、重启不清除，不因超时自动解除。
5. **解除须 Owner 明确操作**：`POST .../emergency-stop/clear`
   Owner-only；非 Owner 解除被拒并记审计。
6. **审计四事件**：`governance.emergency_stop`（急停）、
   `governance.estop_cancel_requested`（取消请求与确认结果）、
   `governance.estop_actually_stopped`（实际停止）、
   `governance.emergency_stop_cleared`（恢复）均写入审计链。
7. **未接入面不宣称受保护**：覆盖清单
   `EXECUTION_SURFACE_COVERAGE`（wired 4 / exception 7）为事实源；
   状态面 `coverage` 字段与控制台文案如实列明 exception 面
   不受此闸保护。exception 面接线（workflow engine /
   local_scheduler / agent_runtime / team_service 派发 /
   selfmod apply）与双急停系统统一（桌面 automation 令牌与治理
   急停同步）为已登记例外，V2.0 前补齐。

- **语义对齐**：急停就是 S3-1 三停机条件里的第三条「人类主权事项」
  在全局的形态（`stop_kind=human_sovereign`），不另造一套平行语义。
- 急停期间工具白名单检查一律不放行。

## 检查点（执行前必查）

| 执行面 | 检查点 |
|---|---|
| 工具分发总入口 | `JarvisAssistant._execute_tool` 先查 `execution_blocked()`，执行段 `track_inflight("tool_dispatch")` 登记在途 |
| 常驻泵 | 网关默认绑定 gate 在试用期检查之前先查治理状态（`pump_binding.build_governance_gate`）；执行段登记在途 |
| 派活队列 | `DispatchQueue.start_next` / `start_by_id` 领取前查治理状态 |
| 例程 | `RoutineRunner.run_once` 执行前查治理状态，拦停记一条 skipped 运行记录；执行段登记在途 |
