# AgentScope 审计（2026-12-29）

对象：agentscope-ai/agentscope，约 3.7 万星（队列快照），阿里
AgentScope 2.0：ReAct 循环（结构化输出、实时打断/恢复、工具批量
顺序/并发执行）、Toolkit（Python 工具/MCP/技能）、多供应商模型、
上下文自动压缩与工具结果卸载、统一事件总线、Permission & HITL、
Middleware 钩子、长时记忆、工作区/沙箱；另有 Agent Service
（多租户多会话、Agent Team 领队派活、渠道、RAG、Hub、调度）。
浅克隆静态审计纯文本，未安装未运行，临时克隆已清理。

许可证：LICENSE 原文核实 Apache-2.0，Copyright 2024 Alibaba
（附带 socket.io/jquery/bootstrap 等 MIT、字体 OFL 声明）。
可直接用代码保留声明；本批只学设计未复制代码。

## 三堆

已有更强：
- 审批门/硬底线常开——它的 permission bypass mode 一键绕过确认，
  贾维斯不学，审批不关。
- Space 隔离、派单 claim 防撞车、记忆溯源、无默认模型（Hughes 选）。
- 压缩保真判定（caveman 批）、工具形状/风险/敏感键唯一权威。

缺且值得学（已落地）：
- **工具批量执行模式判定**：它批量工具分顺序/并发，贾维斯此前无
  此权威，并行安不安全没判定门。落地 `src/common/tool_value.py`
  唯一权威 `judged_tool_batch_mode`：全是精确拼写 read 且无批内
  依赖才 concurrent；任一 write/external 或批内依赖强制
  sequential；依赖指向批外/自身、重名、垃圾拼写、超 16 个一律
  拒绝不猜。

不学：
- permission bypass mode（审批常开不让步）。
- 框架/服务整套引入（第二套编排权威，与六核心重叠）。
- 默认绑 DashScope/任一供应商、Hub 一键装技能/MCP 默认面。

登记触发：
- 打断/恢复判定：checkpoint 精确 + 在途写状态不明绝不恢复，
  待真执行循环接线。
- TeamPipeline 领队派活判定（成员上限/派活留痕），待 Bot 协作面。
- SOP 多步标准流程判定、工具结果卸载标注+原件取回，待真任务面。
- Middleware 钩子顺序判定，待循环钩子面。

## 逐点嘲讽还账

1. 人家批量工具顺序/并发有判定，贾维斯并行靠感觉——本批已还。
2. 人家打断能恢复、领队能派活，贾维斯真循环/真派活面仍欠——
   登记触发未还。
3. 人家约 3.7 万星 PyPI 能装、服务能跑，贾维斯 CI 红/真后端
   没接/Windows 没验/正式包没有——仍欠如实，黑粉顶死盯着。
4. 人家 bypass 是卖点，贾维斯审批常开——立场不改，不算欠账。

## 验证

守卫 `tests/test_agentscope_audit_20261229.py` 先红（ImportError）
后绿 4 passed，`--noconftest` 标注，终态以 CI 为准；ruff F,E9 净。
稀疏树内无其他 tool_value 测试，窄回归即本守卫，如实标注。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、真循环接线。
