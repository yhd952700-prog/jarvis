# Firecrawl 审计（2026-12-29）

对象：firecrawl/firecrawl，约 21 万星（队列快照）。许可证原文核实：
根 LICENSE 为 GNU Affero General Public License v3.0（AGPL-3.0）——
受限，只学设计，不拿代码；SDK/MCP 为 MIT，本批未用其代码。
只静态审计公开资料，未安装运行，未抓真实站点，临时克隆已清理。

它是什么：网页转 LLM 干净数据 API——scrape 单页、crawl 整站、
map 列 URL、search 搜索带正文、batch、interact、agent；云端含
代理与 anti-bot（Fire-engine 不在开源仓）。

## 三堆
- 已有更强：审批门、Space 隔离、SSRF/egress 判定、CDP 绑定令牌、
  域名限定密钥填充、快照 ref 过期、Trafilatura 正文提取带诚实回落。
- 缺且值得学（已落地）：爬取范围判定——种子主机/深度/页数预算
  围栏，离站与子域默认拒绝、显式 opt-in。落地
  `src/common/crawl_value.py` 唯一权威：同主机才许访，真子域
  （后缀仿冒拒绝）须 exact True，深度/预算 exact int 有界，
  垃圾/带凭据 URL/javascript: 一律拒绝，fragment 不算新页。
- 不学（禁区）：stealth 绕反爬、住宅代理绕封、CAPTCHA 代解、
  云端默认、keyless 抓取当默认面。
- 登记触发：map 先行便宜探路判定、changeTracking diff 证据面、
  include/exclude 路径前缀判定、robots/sitemap 遵守面接线。

## 逐点嘲讽还账
1. 人家 crawl 有 limit/depth 围栏，贾维斯连范围判定都没有——本批还账。
2. 人家 map 一次列全站 URL，贾维斯探路靠猜——登记触发，未还。
3. 21 万星三端能跑 vs CI 红/真后端没接/Windows 没验/正式包没有——仍欠。
4. 人家云端 anti-bot 是卖点，贾维斯禁区不学——合规欠账不还，立场不改。

验证：守卫先红（模块缺失）后绿 4 passed，ruff F,E9 净；
窄回归 web_check 收集红为稀疏树缺 src.ai 基线（diff 仅新文件），
--noconftest 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、
真抓取、Windows 真机、Hughes 目检。
