# 计量核查 2026-12-27

范围：计量残留面——`record_mock_usage` token 入参/判定
回填、`cap_fuse_check` bot 身份/状态读面、`_raise_selected`
error_source、savings pricing_status 回填。billing-check
双引擎适配、savings-check savings_estimate token/outcome
已判定面未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/billing_value.py`，
token 委托 cost_value、金额委托 money_amount、标志委托
bool_value，不另立副本）：
1. bool/float/天文 token 照写 mock 用量（True→1、1.9→1、
   10**18 原样）。现写前判定，垃圾 ValueError 零写入；
   负数/未开启口径不变。
2. 篡改 gate failure 未知值照写、篡改 tokens verdict
   负/天文照写、容器 verdict 崩 int()。现只认 TS 核真发
   形状且 verdict token 与判定入参一致，余 fail-closed
   零写入。
3. cap_fuse 状态原样骑行：容器 cap_usd（secret）/NaN cost/
   inf ratio 回吐，`"false"` capped 读熔断、裸串
   unknown_models 原样。现金额/比率/标志/名单全判定，
   垃圾读 None/False/[]，真状态保活（capped=1 仍熔断）。
4. 容器/十万字 bot_id str()（secret）进状态查询与回吐。
   现身份先判定，垃圾零触达。
5. 篡改 error_source 原样回吐、pricing_status 容器骑行。
   现只认已知 source 中性报错，状态只认 priced/
   unknown_price，余读 unknown_price。

验证：守卫先红 5 后绿 5；窄回归守卫+e22+dual metering+
savings+billing 22 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
