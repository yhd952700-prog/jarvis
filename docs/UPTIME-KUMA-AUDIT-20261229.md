# Uptime Kuma 巡逻审计登记 2026-12-29（第四席）

对象：louislam/uptime-kuma，96065 星（2026-12-29 GitHub 仓库页实查），自托管可用性监控：HTTP(s)/TCP/关键字/JSON 查询/Websocket/Ping/DNS/Push/Steam/Docker 监控、20 秒间隔、90+ 通知服务、多状态页可绑域名、证书信息、2FA。
许可证 **MIT**（GitHub SPDX 实查，LICENSE 文件在仓，原文逐字未验如实标注），可直接用保留声明。本批只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。不宣称全球完整。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定、Prometheus 指标抓取判定（队列 109）、健康/探针判定。
- 缺且值得学（已落地）：**可用性监控准入判定** `monitor_value.judged_uptime_monitor/uptime_monitor_may_run` 唯一权威——具名 Space、只许注册监控类型、目标须主人批准、凭证永不进目标、私网目标须主人批准、间隔 20–86400 秒/超时小于间隔/重试 ≤10 有界、外部通知须主人批准、公开状态页须主人批准、垃圾读 None 永不监控。
- 不学：整套 Node/Vue 当第二监控/控制台权威、默认全网卡监听、90+ 通知默认外发、公开状态页默认发布、Steam 等无关监控类型、单实例无 RBAC 照搬。
- 登记触发：监控注册表由真服务清单生成、证书到期判定、push 心跳令牌轮换、状态页内容脱敏、通知去重/静默窗，待真监控接线。

## 验证
守卫先红 ImportError 后绿 5 passed；窄回归 uptime-kuma+prometheus+umami+posthog 15 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。盲抽 seed20261229d：push+20 秒放行、19 秒具名拒绝。
七帽自嘲：判定又添一块砖堆山冒充进展，真监控没接主人日常，主人今天在贾维斯里看不到一个服务死活；老四条全欠。承诺：真监控接线随真后端切换复核，估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还。
未验：LICENSE 原文逐字、CI 终态、全量 conftest、真监控接线、Windows 真机、对方运行时、Hughes 目检。
