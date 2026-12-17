# LangGraph 决策 + Pydantic AI 试点（2026-12-17 分片2）

基线 integration/jarvis-2.0 @f8714d42。依据 REPORT-global17-runtime
P0-1/P0-2。本轮结论均有代码/实测证据，不只读 README。

## 决策：LangGraph 分阶段采用子集（shadow 先行），不采用为权威

三选一裁定：**分阶段**。不整套采用（第二权威风险），不立即移除
（checkpoint/interrupt 是真实短板且已装依赖），不许继续悬空——
本轮落 shadow 真执行 + 晋升/移除双门，门不过即走移除路径。

### 现状证据（实查）
- 依赖：uv.lock 锁 langgraph 1.2.20 / langchain-core 1.7.6 /
  langchain 1.4.9 / checkpoint 4.3.1 / prebuilt 1.1.1 / pydantic
  2.14.3；pyproject 下限 langgraph>=0.2.0、langchain>=0.3.0 已陈旧。
  langgraph-checkpoint-sqlite **不在 lock、未安装**。
- 旧适配模块 src/ai/langgraph_workflow.py（760 行）实际是死代码：
  SqliteSaver 导入失败 → LANGGRAPH_AVAILABLE=False（实测），引擎构造
  即 RuntimeError；grep 无生产调用方（仅 tests）；HITL 是 passthrough
  human_node，非 interrupt()；直连 ChatOpenAI + env key，绕 Model Hub
  绑定/权限/Space/审计；WorkflowState(Dict) 非 TypedDict。
  ENGINE_AUTHORITY=experimental，护栏 tests/test_workflow_engine_
  authority.py 钉死 SSOT=手写 DAG goal_task_graph.py。本轮不动它
  （处置随晋升/移除门一并做，避免半删）。
- 现行 workflow/engine.py（1470 行）已具备：run/step 落库、
  waiting_approval 真停、decide 后 resume、audit-first、拒绝/超时终止。
  workflow/checkpoint.py（555 行）CheckpointManager 未被 engine 使用
  （仅 tests 引用）；running 态进程重启 recover 未找到——这是短板。
- LangGraph 1.2.20 core 实测可用：StateGraph + MemorySaver +
  interrupt()/Command(resume) 暂停-恢复、get_state_history 回放。
  注意 interrupt 节点 resume 时整体重执行，gate 节点须无副作用/幂等。

### 本轮落地（低风险最小接入）
src/ai/langgraph_shadow.py：flag JARVIS_LANGGRAPH_SHADOW_ENABLED
默认关（关时零 langgraph import）；开启后真执行 prepare→interrupt
审批门→execute/rejected，与现行审批转移表 shadow 对比
（matches_reference）；thread_id 带 space 前缀，无 space 拒绝；
checkpointer 用 MemorySaver，不引入新依赖、不落第二状态库。
tests/test_langgraph_shadow.py 5 用例真执行通过。

### 治理壳保留（晋升时不变）
身份/Space/权限/审批/审计唯一权威仍是 JARVIS（Registry、
permission_center、approval 漏斗、workflow store）；graph state 只
作派生执行影子，禁止双写权威；模型调用只经 Model Hub 绑定；
只用 MIT 库 core（+晋升时 checkpoint-sqlite），绝不引入
langgraph-api（Elastic-2.0）/LangSmith；prebuilt maintenance-only 不用。

### 晋升门（全过才晋升子集为 workflow 可选后端，估 12–20 人日）
1. 持久 checkpoint：引入 langgraph-checkpoint-sqlite（MIT）或自研
   BaseCheckpointSaver 落 JARVIS 库；杀进程重启续跑实测（审批等待
   跨重启、running 节点恢复）优于/等价现行 engine。
2. 审批桥：interrupt payload ↔ 现有 approval 待办双向映射，审计
   事件不丢、未批零执行、拒绝/超时语义等价。
3. Space 隔离负向测试：跨 Space thread_id 不可读/不可 resume。
4. 依赖收紧：langgraph>=1.2,<2、langchain-core>=1.7,<2 并 relock
   （本轮无 uv 且配额紧张，未改 pyproject 核心下限，晋升/移除时做）；
   删 langchain/langchain-community/langchain-openai 中无用者，
   旧 langgraph_workflow.py 删除或重写，ENGINE_AUTHORITY 与
   MAPPING 同步更新，护栏测试改钉新归属。
5. 安装包体积/冷启动复核；shadow 对比在真实长任务上一致率达标。

### 移除路径（门不过，估 2–3 人日）
删 langgraph_shadow + langgraph_workflow + 相关测试，移除
langgraph/langchain 四依赖并 relock，保留手写 DAG + 自研
checkpoint 并补 running 重启恢复。回滚（本轮）：flag 默认关，
unset 即回滚；删两新模块+两测试文件即完全撤销，无数据迁移。

## Pydantic AI 试点（P0-1）
- 许可证：MIT（上游仓 LICENSE 实读，Pydantic Services Inc.）；
  Logfire/Gateway 为仓外商业，本试点不用，云依赖零。
- 落地：src/ai/pydantic_ai_pilot.py，flag
  JARVIS_PYDANTIC_AI_PILOT_ENABLED 默认关；可选 extra
  [pydantic-ai] 钉 pydantic-ai-slim==2.82.0（dbos pilot 先例，
  不进运行期依赖）；未装抛 PilotUnavailableError 不编结果。
  oss-registry 已登记 guarded。
- 实测（/tmp 隔离装 2.82.0，Mock 模型如实标注）：FunctionModel
  结构化输出（PilotOutput summary/score 类型校验）+ lookup 工具
  requires_approval 延迟审批闭环——批准后执行且 deps 带
  space/agent 记录，拒绝零执行；TestModel 结构化输出通过。
  无真 Key，未冒充真外部调用。
- 与现有模型适配层对比：现行 providers.py（4951 行）+
  model_hub/runtime.py 已有协议映射/绑定/fallback/凭证内存注入，
  结构化输出靠 response_format 透传 + apply_structured_output
  事后校验；Pydantic AI 增量在类型化契约（output 校验重试、
  工具参数 schema、deps 注入、deferred approval 原语、usage）。
  适配面是一个执行适配层，不换 provider 权威：真实接入时模型
  必须由 Model Hub 绑定构造，禁止试点自建 provider 配置/Key。
- 晋升门（估适配层 4–6 + QC 2 人日）：真 Key 经 Model Hub 绑定
  实测（结构化任务双跑：校验通过率/token/延迟不劣于现行）、
  审批接现有漏斗、用量回写 usage_meter、出网仅模型端点、
  只用稳定子集（Agent/tool/output/deps/deferred approval）。
  回滚：flag 关 + 不装 extra 即零影响。
