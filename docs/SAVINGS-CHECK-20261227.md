# SAVINGS-CHECK 2026-12-27

范围：节省残留面——auto_pick `_savings_value` verdict 回填、
context_compression `tokens_saved`、metering `savings_estimate`
token 入参/outcome 回填。pricing distill_savings、routing_quality
savings、cost_optimizer 已判定面未重做。探针先实证。

真缺陷与修复（判定唯一权威 `src/common/savings_value.py`，
委托 router_value.savings_or_none / cost_value.cost_tokens_or_none）：
1. 篡改 verdict `kind=nan/inf/-inf` 照回 NaN/inf 节省；value
   容器崩、bool 读 1、"1e999" 读 inf、neg_zero="false" 读 -0.0、
   非 dict fact 崩。现 plain dict + 有限有界真数，余读未知 None。
2. `tokens_saved` bool 读 1、负 after 读 150、容器/串崩、天文
   负数、NaN 照回。现两计数判定，垃圾读 None，真差保活（含负）。
3. metering token bool 照算、天文 token 节省 1e27 照报；篡改
   outcome 容器崩、"nan"/inf 照回。现 token 判定拒绝，outcome
   只认有限有界数/规范十进制串，余读 None。

验证：守卫先红 5 后绿 5；窄回归守卫+dual metering+compression+
dual model-pick+e22 metering 28 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
