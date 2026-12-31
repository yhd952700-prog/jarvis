# PRICING-CHECK 2026-12-27 定价核查续批

范围：`price_value` 判定残留、CostManager 定价表读面、
`distill_savings`；price-sweep/cost/usage/billing 已判定面未重做，
探针先实证。

## 真缺陷与修复（判定唯一权威 `src/common/price_value.py`）
1. 篡改 verdict `value="nan"/"inf"/"-1"/"1e999"` 照收为价格。
   现读面复判有限非负，垃圾读未知价 None。
2. evil pricing dict 子类 `get`、float 子类 `__float__`、provider
   `.value` 属性崩且 secret 外抛。现 plain dict/exact 数值/try
   getattr，钩子不跑，中性 None。
3. flat 表篡改 NaN/负照回。现 `_finite_price_or_none` 复判。
4. CostManager 定价表篡改负/NaN/inf/bool/容器/短 tuple/字符串
   照回（负成本/NaN 成本/崩），unhashable provider/model 崩。
   现 `unit_prices_or_none` 判定，垃圾读未知价；免费 provider 不变。
5. `distill_savings` 价格 NaN/负/bool/inf 假 `saved ok`、容器价崩；
   坏行（非 dict/字符串/容器计数/bool 计数/巨大 token）崩。
   现价格走 `token_price_or_none`、计数走 `cost_tokens_or_none`，
   垃圾读 unknown 不记 0，真价真行节省不变。

## 验证
守卫先红 7 后绿 7 passed；窄回归 price/savings 16 passed、
sre pricing+cost-check 19 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真供应商账号。
