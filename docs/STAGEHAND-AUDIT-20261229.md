# Stagehand 审计（2026-12-29）

对象：browserbase/stagehand，约 2.6 万星，v4 线。LICENSE 原文核实
MIT，Copyright (c) 2024 Browserbase Inc.，可直接用保留声明；本批
只学设计未复制代码。浅克隆临时目录静态审计（LICENSE/README），
已清理，未安装未运行，未操作真实站点/账号。HEAD 5ef2e6f
（2026-12-24）。

它是什么：浏览器代理 SDK，三原语 act（自然语言动作）/observe
（返回真实选择器，凭证不进模型）/extract（schema 校验结构化
提取），配 Playwright 式确定性 API；结果缓存自愈（站点改版自动
刷新动作方式）；v4 删自主 agent()，改 code mode/自有工具循环；
云端 Browserbase 为付费生产层。

## 三堆
- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与
  CDP 绑定判定、快照 ref 过期判定、域名限定密钥填充、网络头
  默认脱敏、代理空间归属、origin 允许/阻断判定、无默认模型。
  它 act 无审批直跑、页面文本可 steering 动作（提示注入面），
  贾维斯审批常开更强。
- 缺且值得学（已落地）：缓存动作重放判定——贾维斯此前无此
  权威。落地 browser_value.judged_action_cache /
  cached_action_may_replay 唯一权威：缓存选择器只在观察时同源
  （scheme/host/port 精确，默认端口归一）且未过期才 replay；
  源变了/过期读 heal（重观察，绝不重放旧选择器）；垃圾源/
  URL/选择器/年龄拒绝 None 永不重放。
- 不学：无审批自然语言直跑、云浏览器默认、远程缓存把动作
  结果送服务端默认、页面指令当可信、商标品牌照搬。
- 登记触发：observe 选择器交回确定性代码填凭证全链路（与
  secret_fill 接线）、extract schema 校验提取面、缓存命中
  成本/延迟计量、deep locator 嵌套 iframe/Shadow DOM 面。

## 逐点嘲讽还账（全球作者/路人黑粉，无禁区）
1. 人家缓存自愈是卖点，贾维斯缓存动作连重放判定都没有
   ——本批已还。
2. 人家 observe 选择器让凭证不进模型，贾维斯只有填域判定
   ——登记触发，真链路未接仍欠。
3. 人家 v4 敢删 agent() 认怂自主循环，贾维斯判定堆山真运行
   没接——仍欠。
4. 2.6 万星三端 SDK 能装，贾维斯 CI 红/真后端没接/Windows
   没验/正式包没有——仍欠如实，顶死盯着。

验证：守卫先红 ImportError 后绿 4 passed；窄回归 stagehand+
agent-browser 8 passed（--noconftest 标注，browser_check_guards
稀疏缺 src.ai 基线收集红如实，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、真浏览器、Windows 真机、对方
运行时、Hughes 目检。
