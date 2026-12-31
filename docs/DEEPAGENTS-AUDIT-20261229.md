# deepagents 审计 2026-12-29

对象：langchain-ai/deepagents，约 3.2 万星，0.7.58。LICENSE 原文核实
MIT，Copyright (c) LangChain, Inc.，可直接用代码保留声明；本批只学
设计未复制代码。浅克隆触发执行风险检查后删除临时克隆，只静态审计
公开资料，未安装未运行未碰账号。

它是什么：LangChain 的 batteries-included agent harness，建在 LangGraph
上：write_todos 规划、文件系统、隔离上下文子代理、上下文摘要与工具
输出落盘、持久记忆、human-in-the-loop 审批、技能按需加载。

## 三堆
- 已有更强：审批门/硬底线（它 trust-the-LLM，边界靠工具/沙箱自觉）、
  Space 隔离、记忆溯源、派单 claim 防撞车、无默认模型、形状判定
  唯一权威。
- 缺且值得学（已落地）：todo 规划清单判定——贾维斯此前无此权威。
  落地 `src/common/todo_value.py` 唯一权威：pending/in_progress/
  completed 精确三态，垃圾状态绝不默认，同时至多一个 in_progress，
  有界、去重、空条目与多余键拒绝；`todo_may_start` 已有进行中拒绝
  再开。对方把单进行中留给提示词自觉，贾维斯判定层硬拦。
- 不学：trust-the-LLM 安全模型、默认模型预选、shell execute 默认面、
  整包 LangGraph 依赖当核心（第二判定风险）。
- 登记触发：工具输出落盘卸载判定、子代理隔离上下文预算、摘要触发
  阈值判定，待真运行面接通。

## 逐点嘲讽还账（嘲讽无禁区）
1. 人家 write_todos 三行接入规划，贾维斯连 todo 判定权威都没有——本批已还。
2. 人家 pip install 三行跑起来，贾维斯正式包没有——欠着。
3. 人家子代理隔离上下文真跑，贾维斯判定层堆山真运行没接——欠着。
4. 人家 0.7.58 发版勤，贾维斯 CI 红、Release 为零——欠着，CI 线在还。
5. 人家 trust-the-LLM 你审批常开——这条贾维斯更强，不还反嘲。

## 验证
守卫先红（ModuleNotFound）后绿 4 passed；窄回归 deepagents+crewai
8 passed，`--noconftest` 标注，终态以 CI 为准；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实。未验：CI 终态、全量 conftest、
Windows 真机、对方运行时、Hughes 目检。
