# 经济核查 2026-12-27

范围：经济残留面——Budget/Billing/Economy 篡改状态与
verdict 回填、子类组合、execute action、cache ratios、
fact/verdict 错误文本。usage 价格表/聚合、billing-b
economy_billing 适配、ledger 批量已判定面未重做，
探针先实证。

真缺陷与修复（判定唯一权威
`src/common/economy_value.py`，委托 ledger/budget/usage
不另立副本）：
1. 子类假引擎照组合、execute 垃圾 action 跌穿真扣费、
   容器 model 原样回吐。现精确类型、action 只认 TS
   真发形状且与状态一致、model 先判定。
2. price verdict `unknown="false"` 读未知、负/NaN 成本
   照入账、cache 负/inf/容器毒化聚合、status 容器骑行。
   现 verdict 全判定，垃圾零聚合。
3. cache_ratios 垃圾 verdict float() 崩且 secret 回吐、
   负/nan/bool 比率照收、容器 model str()。现有界判定。
4. 篡改预算：负预留 consume 倒贴、容器预留崩且丢预留、
   裸串预留表崩、`_blocked="false"` 读未冻结、NaN total
   照报。现状态全判定，垃圾 fail-closed 不动账。
5. budget_report verdict 原样信任（NaN remaining、负数、
   `"false"` count/blocked）。现全判定。
6. 篡改价格表绕过构造判定。现每次使用重判定，垃圾拒绝，
   has_price 读 False。
7. 转换错误消息含输入原文（secret 骑行进 IPC/异常）、
   verdict 错误 dict/type_name 原样回吐、fact_error 缺
   field KeyError。现只留类型/通用文案。

配套：usage/ledger 守卫 mock 改 TS 真形状
（priced/estimate/reserve/consume、全 price 行），
断言不降。

验证：守卫先红 8 后绿 8；窄回归 economy+usage+
budget-c+ledger-c+billing-b+dual economy+test_economy
79 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 b（2026-12-27）影子/隐形/一致性

范围：经济残留影子/隐形/一致性形状；economy-a 篡改/
verdict、usage/billing/ledger/budget 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/economy_value.py`（影子字段委托 audit、
预留身份委托 budget、模型身份委托 usage，不另立副本）。

真缺陷与修复：
1. 预留表影子身份分裂（全角/NBSP 第二预留）、同形/
   填充/纯标点/保留/拆分 secret id、evil dict/str 钩子
   照骑。现规范一身份、重复拒绝、exact 容器。
2. -0.0 骑行 money/ratio/cache；finite 巨 int 崩、evil
   数值钩子。现 -0.0 归一、exact 有界。
3. 影子 verdict 字段/词被藏（全角 unknown/action/
   pricing_status 读缺席）、evil action/dict 钩子。现
   影子字段/词读真值、exact+影子冲突拒绝。
4. 篡改状态 consumed/reserved 超 total 照报；init
   verdict 编造 total 静默改预算；budget report 编造
   remaining/reserved/total/blocked（含影子 blocked
   藏翻转）。现状态不变式 + report 与判定状态全对账。
5. ledger/usage 报告编造：重复 identity 覆盖、counts/
   complete/status/totals 与行不一致、unknown 重复、
   影子模型第二身份。现逐行对账、规范模型一身份。
6. execute consume 失败仍 ok=True（账本扣、预算没扣）、
   record 篡改聚合中途崩、evil tokens 钩子、secret
   类名骑 IPC、has_price 全角模型读 False 而 estimate
   照价。现 consume 失败抛错、聚合先判定、exact
   tokens、类型名白名单、has_price 规范身份。

验证：守卫 `tests/test_economy_check_b_20261227.py`
先红 6 后绿 6；窄回归 economy/dual/usage 73 passed、
billing/budget/ledger/metering/savings 116 passed /
1 红为 stash 基线同红（savings-a 守卫与 savings-b
语义不一致，非本批引入；`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。存量坏行读面拒绝/
清洗不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：record_usage tokens
须 exact int/float，全角模型/预留 id 规范化为一身份，
保留/纯标点预留 id 拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
