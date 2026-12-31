# 成本核查续批 2026-12-27

范围：成本残留面——model-gateway `CostOptimizer`
（`src/model_gateway/cost_optimizer.py`）模型价/记录/预算/
投影/批量/异常/统计形状。
已查安全未重做：双 CostManager 与 cost_value 首批
（cost-check-20261226）、预算身份/回填（budget-check）、
成本提醒（alert-check）、价格/金额 TS 核、用量账本、
cost_routing/metering TS 判定适配面。

## 核查结论（真缺陷，探针实证）

- 身份容器崩/骑行：容器 model_id set/calculate/track
  unhashable 崩；容器 entity_id 原样存进预算并回吐
  （repr 含 secret）；非记录 track AttributeError。
- 负/NaN 成本拉低花费：负 cost 记录把 budget spent
  拉成负数、超限请求读 near_limit 放行；NaN cost
  毒化 spent，check_budget 读 within_budget 放行；
  NaN limit、NaN/负 request_cost 同样读 allowed。
- 旗标假真：cache_hit="false" 计 cache hit 并加节省。
- 形状垃圾照收：负/NaN/bool 模型价、bool token、
  容器 user_id/timestamp、metadata secret 原样保留、
  threshold=80/NaN、垃圾 period。
- 读面崩/毒化：plan_batch batch_size=0 除零、负请求数；
  detect_anomalies 垃圾 window/threshold 崩、篡改
  timestamp 行整表崩；get_usage 字符串 start_time 崩；
  get_stats/repr 篡改行 NaN 毒化；预算属性垃圾崩。

## 修复

判定扩唯一权威 `src/common/cost_value.py`
（money 委托 money_amount、threshold 委托 ratio_value、
metadata 委托 log_value.judged_jsonable、旗标委托
restart_value.judged_flag，不建第二权威）：写面身份/
金额/token/计数全判定，垃圾 ValueError 零写入；
check_budget 垃圾 limit/spent/threshold/request 一律
invalid_budget 不放行；读面只认判定行，篡改行跳过
不回写不删；预算属性垃圾 fail-closed（over/near
读 True、remaining 读 0）。

## 验证

守卫 `tests/test_cost_check_20261227.py` 先红 6 后绿 6；
回归 cost-20261226 + TestCostOptimizer 同跑
28 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 残留

存量坏行只跳过读面不回写（Hughes 已批删坏行，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型结算。

## 续批 b（同日）

范围：成本异常适配面（`src/ai/cost_anomaly.py`）残留形状；
TS 分档判定、CostOptimizer、双 CostManager、预算/提醒/
账本已判定面未重做，探针先实证。

真缺陷：天文 int 账行 OverflowError 整扫崩；裸串/dict/
None rows 逐字迭代或崩；容器/bool/NaN min_days/threshold
崩或骑行 IPC（threshold 错误回吐原值）；rows_truncated=
"false" 读 True；容器 today 崩；十万字 actor 骑行报告；
scan_and_pause paused="false" 读已暂停（假暂停）、容器
delegated_to 骑行、非 dict 结果崩；核心 verdict 盲信
（容器 tier/median 骑行、缺行 KeyError、无 median 的
anomaly 崩）。

修复：判定扩唯一权威 `src/common/cost_value.py`
（min_days/threshold/actor/verdict 清洗，旗标委托
restart_value.judged_flag、金额委托 money_amount）；
入参垃圾中性 ValueError 零回吐；verdict 词表外 tier 降
insufficient_data、无判定 median 的 anomaly 不暂停；
存量坏行只计数不回写不删。

验证：守卫 `tests/test_cost_check_b_20261227.py` 先红 7
后绿 7；回归 cost 20261226/27+anomaly-small+residual
23 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 sidecar 分档（本地缺 portalocker，
守卫 mock 判定面）。

## 续批 c（同日）

范围：`CostTracker`（`src/cost/cost_tracker.py`）残留形状；
CostOptimizer/异常适配/CostManager/预算/提醒/账本已判定面
未重做，探针先实证。

真缺陷：metadata 密钥名原样存入并导出 JSON、object/巨型
metadata 照收、`metadata=[]` 静默读空；篡改 amount
NaN/负数毒化 total/aggregate 并崩 JSON、垃圾 category 崩
CSV、inf timestamp 崩聚合、容器 provider 崩 by_provider
且 secret repr 进 CSV；建议/预测形状未判定 to_dict 崩；
篡改 budget spend 崩 remaining/utilization/is_over；
垃圾 aggregate period 静默读 monthly；垃圾行崩
total/JSON；垃圾 alerts_fired/NaN spend 在 record_cost
已 append 后崩；导出容器路径 TypeError。

修复：判定扩唯一权威 `src/common/cost_value.py`
（record/suggestion/forecast/budget 视图，metadata 委托
log_value、金额委托 money_amount、比率委托 ratio_value）；
写面 metadata 清洗、形状垃圾 ValueError 零回吐；读面只认
判定行，垃圾/篡改行跳过不回写不删；篡改预算
fail-closed（over True、remaining 0、utilization 1），
record_cost 跳过篡改预算不崩；导出只出判定视图。

验证：守卫 `tests/test_cost_check_c_20261227.py` 先红 6
后绿 6；回归 cost 20261226/27/b+comprehensive+residual
78 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行只跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真模型结算。

## 续批 d（同日）

范围：CLI 成本预算/提醒 Python 面（`src/cli/cost_commands.py`
CliBudget/BudgetAlert/create/add/list）；TS 聚合判定、
CostOptimizer/异常/Tracker/CostManager 已判定面未重做，
探针先实证。

真缺陷：负 amount/spent 照收（负花费读成余量）、垃圾
period 照收、十万字 name 照收、垃圾 created_at/
triggered_at 照收、负/万级 threshold_pct 照收；篡改
budget/alert 行（NaN amount、alerts 裸串、dict 行）崩
list_budgets/list_alerts；add 回吐未判定 threshold。

修复：判定扩唯一权威 `src/common/cost_value.py`
（cli budget/alert 视图，label/period 复用既有判定）；
写面垃圾 ValueError 零写入、name/period 规范化同键；
读面只认判定行，篡改行跳过不回写不删，坏 alert 行
丢弃不崩整表。

验证：守卫 `tests/test_cost_check_d_20261227.py` 先红 5
后绿 5；回归 cost a/b/c+cli-check 34 passed、
dual cost-cli+comprehensive 53 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净。存量坏行
只跳过不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真模型结算。

## 续批 e（同日）

范围：`src/common/cost_value.py` 唯一权威本体残留
exact/secret/无界形状；cost a/b/c/d 已判定面未重做，
探针只临时目录先实证。

真缺陷：evil str 子类 strip/lower 把 bogus period 读成
daily、二十万空格 period 照收；policy name 查询键
secret 形/二十万字/bidi 照收；secret 形 label 照进
记录与报告；evil int 比较钩子把 10^30 count 读进界、
evil float `__float__` 把负 CLI 金额造 0.5；evil dict
`get()` 造 anomaly verdict、evil-eq tier 原样骑行、
bots 无界逐行 sidecar 调用；secret/bidi/surrogate
description 文本照骑行；suggestion priority/forecast
trend evil-eq 造规范词；`_fact` evil int `__str__`/
`__float__` 钩子与巨 int 整段 str 转换。

修复：判定仍归唯一权威 `cost_value`——label/period/
policy-name exact str、原始长度先判、secret 形委托
`session_value.secret_shaped_text` 拒绝；count/money/
threshold/cli-money exact 数值类型、界 exact 有界；
anomaly verdict exact dict/list 封顶 10000、词表 exact
str；文本 exact 且拒 secret/Cf/Cs；视图词表/容器 exact；
`_fact` exact int/float、bit_length 先判溢出。

验证：守卫 `tests/test_cost_check_e_20261227.py` 先红 5
后绿 5；窄回归守卫+cost 20261226/27/b/c/d 35 passed、
comprehensive 50 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净；tests 零删除。存量坏行
读面清洗不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真模型结算。
