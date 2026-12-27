# 台账核查续批 c 2026-12-27

范围：台账残留面——经济台账批量报表
`BillingEngine.ledger_report` / `estimate_costs`
（`src/ai/economy.py`）行形状、模型身份、核心 verdict
解码，及 `has_price` 模型身份。财务/记账/升级/
selfmod/用量台账已判定面未重做，探针先实证。

## 真缺陷与修复

判定扩唯一权威 `src/common/ledger_value.py`
（模型身份/批量行/identity 索引/计数/旗标/金额/
pricing_status，不建第二权威）：

1. 裸串/dict/None rows 逐字迭代或崩，短行/超长行
   IndexError；现整批 ValueError 拒收、零 IPC。
2. unhashable 模型崩、容器模型当 identity 键骑行
   报表；现模型只认单行有界文本，垃圾整批拒收。
3. `has_price` 容器模型 unhashable 崩；现垃圾读 False。
4. verdict 盲信：identity 越界/字符串崩、unknown=
   "false" 读未知、容器/负 cost 崩或骑行、容器
   pricing_status 原样回吐、unknown_identities 越界
   崩、model_count 字符串崩、total_cost_complete=
   "false" 读 True、error.row 字符串崩、非 dict
   verdict 崩；estimate 缺行 zip 崩。现全判定，
   篡改 verdict 一律 RuntimeError fail-closed，
   不回吐原样、不编成本。

合法行（含生成器 rows、3–5 元组）与合法 verdict
口径不变；token 值仍走既有 typed-fact 核心判定。

## 验证

守卫 `tests/test_ledger_check_c_20261227.py` 先红 33
后绿 35 passed；回归 ledger-check 首批 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
ledger-b/usage 回归在稀疏树因缺 `sidecar/` 红，
为既有环境面。ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar 判定、Windows 真机。
