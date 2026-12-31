# Ego Lite 审计（2026-12-29）

对象：CitroLabs/ego-lite，约 3 万星（队列快照），2026-04 建仓。
LICENSE 原文核实 MIT，Copyright (c) 2026 CitroLabs，可直接用代码保留声明；
本批只学设计未复制代码。只静态审计公开 README/许可证文本，未安装未运行，
未操作真实桌面/账号，临时克隆已清理。注意：MIT 覆盖仓库（skill+文档）；
浏览器 app 本体是单独免费下载，不在仓库内，不学不拿。

它是什么：给人和代理共用的 Chromium——每个代理一个独立 Space 在后台干活，
共享人的登录态但标签隔离，人前台照常浏览，可随时接管或停止代理 Space；
Snapshot 把页面读成结构化文本，ego-browser skill 接任意代理 CLI。

## 三堆
- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与 CDP 绑定判定、
  快照 ref 过期判定、域名限定密钥填充、隐私遮罩、无默认模型。
  它共享真实登录态默认开，贾维斯审批常开更强。
- 缺且值得学（已落地）：代理浏览器空间归属判定——贾维斯此前无此权威。
  落地 browser_value.judged_agent_space/agent_space_may_act 唯一权威：
  代理只能在自己被分配的 agent Space 行动（actor 与 space_owner 精确相等、
  kind 精确 agent、state 精确 running、human_hold 精确 False），
  人的前台 Space、别人的 Space、接管/停止状态、垃圾一律拒绝。
- 不学：共享真实登录态默认开且无审批直跑、浏览器 app 本体闭源分发照搬、
  迁移 Chrome 数据默认、遥测默认、macOS/Windows 先行 Linux 路线图照抄。
- 登记触发：Space 运行状态可见指示、接管后动作日志回放、
  多 Space 并行上限与 fleet 判定接线、Snapshot token 预算判定。

## 逐点嘲讽还账
1. 人家每代理一 Space 隔离是基本功，贾维斯连归属判定权威都没有——本批已还。
2. 人家接管/停止随时可用，贾维斯真浏览器面还没接——登记触发，仍欠。
3. 人家三万星真浏览器能下载，贾维斯正式包没有/CI 红/真后端没接——仍欠如实。

## 验证
守卫 tests/test_ego_lite_audit_20261229.py 先红（ImportError）后绿 4；
窄回归 ego+agent-browser+browser-use 守卫 12 passed（--noconftest 标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实。
未验：CI 终态、全量 conftest、真浏览器/Windows 真机、对方运行时、Hughes 目检。
