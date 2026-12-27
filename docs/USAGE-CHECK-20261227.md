# 用量核查续批 2026-12-27

范围：用量残留面——BillingEngine 价格表/模型身份/篡改聚合/
usage_report verdict、EconomyEngine 组合形状。用量账本首批
（account_usage/usage_meter/cost_tracker）、key_limits cap、
ledger_report/estimate_costs、BudgetEngine 适配已判定未重做，
探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/usage_value.py`）：
1. 价格表 list/容器键/secret 键条目/bool/字符串/inf/负价照收，
   且浅拷贝调用方事后改价。现全判定深拷贝，垃圾拒绝。
2. estimate/record 模型 list 崩 unhashable、容器模型照进聚合。
   现模型身份判定，垃圾零聚合。
3. 篡改 _usage 崩 usage_report、verdict 原样信任
   （unknown="false"、字符串成本、越界 unknown_indices）。
   现聚合与 verdict 全判定 fail-closed。
4. EconomyEngine 垃圾组合照收。现精确类型判定。

验证：守卫先红 6 后绿 6；test_economy 15 红为稀疏树缺
sidecar 既有环境（stash 对照同红，--noconftest 标注）；
ruff F,E9 净。存量坏行不删。未验：CI 终态、全量 conftest、
真 sidecar、Windows 真机。
