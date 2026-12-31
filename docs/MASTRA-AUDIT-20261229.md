# Mastra 审计 2026-12-29（队列 39）

对象：mastra-ai/mastra，约 3 万星，TypeScript 代理/工作流框架，
HEAD 830e169。LICENSE.md 原文核实：ee/ 目录外 Apache-2.0
（Copyright (c) 2025 Kepler Software, Inc.），ee/ 为 Mastra
Enterprise License 受限、生产须商业许可，本批不碰 ee/。
只学设计未复制代码，临时克隆已清理，未安装未运行。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、任务八状态、唯一权威
  判定层、无默认模型、花费上限。它审批可 bail 成 success，
  贾维斯拒绝永不读成功。
- 缺且值得学（已落地）：suspend/resume 判定。此前贾维斯无此
  权威（workflow_value 无 suspend/resume）。落地
  src/common/suspend_value.py：只有 suspended 可续，须快照已
  落盘、续跑数据过 schema、步骤幂等（防重跑双执行），拒绝
  读 bail_rejected 终态永不 success，垃圾读 None。
- 不学：ee/ 企业代码、托管 Studio/云默认、bail 拒绝读成功、
  整框架替换 Node sidecar、遥测默认。
- 登记触发：resumable stream 重连判定（runId 所有权+TTL）、
  workflow 图形编辑面、evals 数据集判定，待真后端接通。

## 逐点嘲讽还账
①人家暂停等审批有快照续跑，贾维斯连判定都没有——本批还账，
真接线仍欠；②人家拒绝 bail 读 success 是软肋，贾维斯反着
硬拒——立场更强；③人家 3 万星周更真发布，贾维斯 CI 红/真
后端没接/Windows 没验/正式包没有——全欠，黑粉顶死盯着。

验证：守卫先红（模块缺失）后绿 4 passed，ruff F,E9 净，
--noconftest 标注，终态以 CI 为准。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、
Hughes 目检。
