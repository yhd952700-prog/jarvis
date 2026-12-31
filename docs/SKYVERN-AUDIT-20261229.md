# Skyvern 审计（2026-12-29，队列46 AGPL 只学）

对象 Skyvern-AI/skyvern 约2.38万星、164 release，LICENSE/README
原文核实 AGPL-3.0（核心逻辑 AGPL，anti-bot 在托管云不在仓）。
受限只学设计未复制代码，未安装未运行未碰真实站点/账号。
遥测默认开（SKYVERN_TELEMETRY=false 才关）。

## 三堆
- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与
  爬取范围判定、CDP 绑定令牌、域名限定密钥填充、快照 ref 过期、
  缓存重放、元素重定位近并列拒绝、联网只读、无默认模型、
  遥测默认关（它默认开）。
- 缺且值得学（已落地）：浏览器任务停止码+验证判定
  browser_value.judged_browser_task_outcome/
  browser_task_may_complete 唯一权威：任务 error codes 命中即
  stop 且压过验证结果（登录墙永不验证成成功），只有精确 passed
  且无停止命中才 validated，unknown 读 continue 永不成功，
  failed 读 failed，垃圾码/状态拒绝，bool 不冒充验证状态。
- 不学（禁区）：AGPL 代码、anti-bot/CAPTCHA solver/代理网络、
  2FA 代过、云托管默认、遥测默认开、无审批自然语言直跑、
  整套 Playwright 扩展当第二权威。
- 登记触发：工作流块类型判定、validate 证据面（截图/出处）、
  下载文件落盘判定、livestream 干预面，待真浏览器接通。

## 逐点嘲讽还账（无禁区）
1. 人家任务带停止码、validate 有判定，贾维斯连停止码判定都
   没有——本批还账，真浏览器接线仍欠。
2. 人家遥测默认开是软肋，贾维斯默认关——立场更强。
3. 约2.38万星 164 release 能装能跑 vs CI 红/真后端没接/
   Windows 没验/正式包没有/Release 为零——全欠，顶死盯着。
4. anti-bot 是人家云卖点、贾维斯禁区不学——立场不改。

## 验证
守卫先红 ImportError 后绿4，窄回归 skyvern+scrapling+stagehand
12 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真浏览器、Windows 真机、
对方运行时、Hughes 目检。
