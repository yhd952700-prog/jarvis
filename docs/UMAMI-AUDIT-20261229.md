# Umami 审计（队列 107，2026-12-29）

对象 umami-software/umami 约 4.1 万星队列快照，隐私优先
网站/产品分析（无 cookie 访客计数、实时看板、漏斗/留存/
归因/收入、会话回放/热图、分享看板、REST API/MCP 只读）。
许可证核原文：LICENSE「MIT License Copyright (c) 2022
Umami Software, Inc.」「Permission is hereby granted, free
of charge...use, copy, modify, merge, publish, distribute,
sublicense, and/or sell」保留声明即可。结论 MIT 可直接用
保留声明；本批只学设计未复制代码，未安装未运行未克隆未
碰真实账号/站点。注意其自托管默认匿名遥测开
（DISABLE_TELEMETRY 才关）、首登 admin/umami 默认口令，
贾维斯不学。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、
  花费上限、遥测默认关、localhost+审批保留、分析结果
  对账判定、会话回放遮罩准入判定（PostHog 批）。
- 缺且值得学（已落地）：无 cookie 访客计数准入判定
  analytics_value.judged_cookieless_visitor_count/
  visitor_may_be_counted 唯一权威——学 Umami 轮换盐哈希
  计数不存 cookie/原始 IP，贾维斯更严：主人显式 opt-in
  才数（默认关具名拒）、cookie/存原始 IP/指纹/跨站追踪
  具名拒、盐必须轮换（固定盐=永久标识）、尊重 Do Not
  Track、Space 绑定、留存 1–365 天有界、垃圾读 None
  永不计数。
- 不学：整套 Next.js/Prisma/PostgreSQL 当第二分析权威、
  云托管默认外发、遥测默认开、默认口令、分享看板公开
  链接默认、回放/热图整包第二权威（回放准入已有判定）。
- 登记触发：事件属性脱敏判定、分享看板准入判定（主人
  显式/可撤销/过期）、UTM/归因口径判定、计数留存到期
  删除证明，待真分析接线。

## 验证
守卫先红 ImportError 后绿 3，窄回归 umami+posthog+
analytics-check+b 19 passed（--noconftest 标注，终态以
CI 为准），ruff F,E9 净。随机盲抽：retention bool/字符串/
浮点、opt-in 整数 1、cookies 字符串均读 None 不计数
（守卫覆盖）。承诺登记：真分析接线随还账第一批真后端
（估计 2026-12-31 至 2027-01-02，估计非承诺），本批
判定不算接通。未验：CI 终态、全量 conftest、真计数/
真分析接线、Windows 真机、对方运行时、Hughes 目检。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家无 cookie 分析真跑、真站点真访客，贾维斯计数
判定本批还账、真分析没接主人日常仍欠，连自己网站有
几个访客都数不出来；法1 约 4.1 万星 MIT 装上真发布，
对 CI 红/真后端没接/Windows 没验/正式包没有/Release
为零老四条全欠；干活方式自嘲：施工队七帽戴齐交的还
是一块判定砖，判定堆山真接线没通，主线派单先撞 claim
格式错一次才派成；法23 人家 Docker 一条命令跑贾维斯
下载点空气；法29 网站分析与订机票陪聊天贸易同级，
哪件都没真接通。
