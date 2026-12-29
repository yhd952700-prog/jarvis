# Scrapling 审计登记（2026-12-29，队列 42）

对象 D4Vinci/Scrapling 约 11 万星，v0.5.4。LICENSE 原文核实
BSD-3-Clause，Copyright (c) 2024 Karim shoair，可直接用保留声明；
本批只学设计未复制代码。浅克隆临时静态审计（LICENSE/README
纯文本）已清理，未安装未运行，未抓真实站点/账号。

它是什么：Python 抓取框架——快速请求、隐身浏览器、解析提取、
并发 spider、代理轮换、MCP/skill 入口；招牌是自适应元素追踪：
存元素指纹，站点改版后按相似度重新定位，不死在旧选择器上。

## 三堆
- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与
  爬取范围判定（Firecrawl 批）、CDP 绑定令牌、域名限定密钥填充、
  快照 ref 过期、缓存重放判定（Stagehand 批）、联网只读判定
  （Agent-Reach 批）、无默认模型。
- 缺且值得学（已落地）：**自适应元素重定位判定**——贾维斯此前
  无此权威。落地 browser_value.judged_element_relocation/
  relocated_element_may_use 唯一权威：最佳候选须过相似度门且
  领先第二名达 margin 才 relocate；弱场读 lost、近并列读
  ambiguous（重新观察，绝不在长得像的两个元素里猜一个点错）；
  垃圾候选/影子键/重复选择器/垃圾门槛一律拒绝。
- 不学（禁区）：stealth 隐身浏览器、TLS 指纹仿冒、Cloudflare
  Turnstile/Interstitial 绕过、代理轮换绕封、CAPTCHA 服务、
  无审批抓取默认面。合规边界立场不改。
- 登记触发：指纹字段形状判定（tag/属性/文本/路径权重）、
  AutoThrottle 礼貌限速判定、pause/resume 爬取状态判定、
  --ai-targeted 式抓取内容防注入标注面，待真抓取面接通。

## 逐点嘲讽还账（无禁区）
1. 人家站点改版自动重定位、贾维斯选择器死了就死——判定本批还账，
   真指纹存储/真浏览器接线仍欠。
2. 人家近并列也敢挑最佳、贾维斯判定层拒绝猜——这条贾维斯更强，
   点错按钮比报错贵。
3. 约 11 万星 58 个 release 能装能跑 vs CI 红/真后端没接/
   Windows 没验/正式包没有——全欠，黑粉顶死盯着。
4. anti-bot 是人家卖点、贾维斯禁区不学——立场不改，嘲讽照单全收。

验证：守卫先红 ImportError 后绿 4，窄回归 scrapling+stagehand
8 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真浏览器/真抓取、Windows 真机、
对方运行时、Hughes 目检。
