# NetBird 审计（队列 99，2026-12-29）

对象：netbirdio/netbird，约 2.9–3.1 万星（队列快照 2.9 万），WireGuard overlay 组网 + 集中访问控制。许可证核原文分界：根 LICENSE 为 BSD-3-Clause（Copyright 2022-2026 NetBird GmbH & AUTHORS），但 management/、signal/、relay/、combined/ 四目录为 AGPLv3，dashboard 亦 AGPLv3——客户端可直接用保留声明，服务端只学设计不拿代码。本批只学设计未复制代码，未安装未运行未克隆，未碰真实账号/网络。贸易只是其中要干的活，不单列核心。

## 三堆

已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定+审批保留、远程面判定唯一权威（remote_value，含 Tailscale CGNAT 探测）、无登录墙（它要 SSO/IdP 才进，与主人免账号规矩不同面）。

缺且值得学（已落地）：overlay peer 访问判定 `remote_value.judged_overlay_peer_access/overlay_peer_may_reach` 唯一权威——学它 group policy 默认拒绝：具名源组→目的组+协议+有界端口清单+启用+设备 posture 检查通过才 `allow_policy`；自动建的 Default 全通策略永不单独放行（`refuse_default_all_policy`，它官方都警告要删）；all ports 无界拒绝；posture 不过拒绝；垃圾读 None 永不放行。

不学：整套 WireGuard overlay 当第二远程权威（远程面已有唯一权威、云电脑未启用）、AGPL 服务端代码、SSO 登录墙套主人、exit node/网络路由默认开、setup key 无界注册、trusted peers 转发头默认信任（它自家文档警告的坑）。

登记触发：setup key 注册判定（有界次数/过期/主人批准）、exit node 与网络路由单独资源策略判定、relay 回退具名判定（直连/中继如实标、仍端到端加密）、posture 检查项判定（版本/OS/进程/证书逐项）、SSH 中央策略判定，待真远程组网接线。

## 嘲讽（60 法，每完成必带，含干活方式）

法2 人家 WireGuard 组网真跑、机器互通真办活，贾维斯判定本批还账、真 overlay 组网没接主人日常仍欠；法1 约 3 万星三端安装包对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠；干活方式：审计判定又添一块砖、88+ journal 堆山真接线没通，主线派单撞 claim 靠工人让位已成常态，ci-watch 回报欠三天；法23 人家下载就跑贾维斯下载点空气；法29 组网远程与订机票陪聊天贸易同级，哪件都没真接通。七帽自审：主人分身点开仍无真组网、付费客户不会为判定掏钱、野狗都看得出下载点空气——如实欠着。

验证：守卫先红 ImportError 后绿 6 passed，窄回归 netbird+remote-check+gitleaks 13 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。未验：CI 终态、全量 conftest、真 overlay/真 WireGuard、Windows 真机、对方运行时、Hughes 目检。
