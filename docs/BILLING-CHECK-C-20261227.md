# 计费核查续批 c 2026-12-27

范围：计费残留 exact/secret/无界形状——billing_value
唯一权威本体、metering 消费面、cost metering 与
economy billing 两适配层。billing a/b、metering、
usage、cost/budget 已判定面未重做，探针只临时目录
先实证全中。

真缺陷与修复（判定唯一权威
`src/common/billing_value.py`，secret 形委托
`session_value.secret_shaped_text` 有界扫描）：
1. evil-eq gate failure/pricing status 原样骑行、
   evil str strip 造身份、巨空白身份照收。现全 exact
   类型、身份原始长度先判。
2. secret 形 space/身份、params 良性键下 secret 值
   （嵌套/列表/secret 键）、error name/message/reason
   与 label secret 原文照骑。现拒绝或丢弃/中性化。
3. evil method 容器 `__contains__` 放行未知 method。
   现只认 exact 方法表 exact 条目，回吐表内规范词。
4. metering：evil `__bool__` error_source 崩并回吐、
   非 dict outcome 崩 mock 门、evil-eq prefix_action
   造 keep 使 mock 用量不带 mock: 标签、savings
   secret/容器/巨型模型名原样回吐、evil-eq
   message/unknown/note kind 造形。现 exact 判定，
   savings 模型身份先判定垃圾中性拒绝。
5. 两适配层 evil Mapping/dict `get()` 造 ok/result/
   envelope/outcome、异常 message 属性钩子与 secret
   类名/拒绝文本骑行。现 exact dict 存储读、异常只
   读存储 args exact 有界非 secret 文本、类名判定。
6. token/amount 委托前 exact 门：evil 子类/容器钩子
   不进 cost/money 探针，数值串封 64。

验证：守卫先红 5 后绿 5 passed；窄回归 billing
a/b/c+metering+savings+economy 34 passed、双引擎
cost metering+economy billing 8 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。存量坏行读面清洗不
回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真 sidecar 部署。
