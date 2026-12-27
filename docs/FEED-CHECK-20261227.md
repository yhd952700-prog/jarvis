# FEED-CHECK 20261227

订阅/feed 残留面核查：market-intel feed 摘要双引擎适配
envelope/build/unwrap/client/sidecar/judge + 调用方条目/
主题形状 + verdict 回填。rss 订阅（rss-check/source-
check-b）已判定面未重做，探针假 judge/transport、只
临时目录先实证。判定唯一权威 `src/common/feed_value.py`
（信封/params/error 委托 failure_value，展示/链接委托
rss_value），TS 判定核心不动。

## 真缺陷与修复

1. **容器骑行摘要/markdown**：容器 space/title/source/
   summary 被 str() 成 repr（含 secret）进摘要与
   markdown，十万字 space 照收，换行标题/来源/摘要/
   主题名伪造 markdown 行，javascript: url 照存，
   五十万字标题/十万字 url 无界。现 space exact 有界
   单 token，展示文本单行有界（标题 500/来源 200/
   摘要 5000/主题 100），url 只认 http/https 有界链接，
   垃圾 owner 读他 Space 丢弃，evil dict 条目中性拒绝
   钩子不跑。
2. **主题假标记**：裸串关键词逐字拆（"gpu" 拆 g/p/u
   假标记）、容器关键词 repr 子串匹配、容器主题名
   骑行。现关键词只认 exact 文本列表（封顶 200/个、
   单个 200 字），裸串/容器零匹配，空主题名不标记。
3. **适配信封垃圾**：容器 space repr 进 IPC、unhashable
   method 崩、未知 method 回吐、裸串 params 崩、secret
   键 params 原样进请求、非映射 response/error 崩
   unwrap 容器 error repr 回吐、transport/sidecar 异常
   原文回吐、垃圾信封触达 sidecar、非映射 outcome
   照收。现全判定 fail-closed，secret 键丢弃，params
   只认 exact staged facts 形状，错误中性文案，垃圾
   零触达 sidecar。
4. **verdict 回填未判定**：entry_index -1、topics -1、
   kept 999/-1、summary_limit -1/999999、duplicates/
   foreign/total 999、额外 secret 键、非映射 verdict
   崩、垃圾 action 静默 fallthrough（空 Space 照过）。
   现七 phase 全与 staged facts 对账（digest items/
   计数、slice kept 含负 limit 旧怪癖、finish total），
   垃圾中性 MarketIntelError。bool limit 旧怪癖保活。

## 验证

守卫先红 5 后绿 **6 passed**
（`tests/test_feed_check_20261227_guards.py`，假 judge
走 contract 层）；窄回归守卫+dual market-intel+
data_ops **23 passed**（含真 TS 核，`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
