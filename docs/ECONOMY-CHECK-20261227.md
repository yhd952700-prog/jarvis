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
