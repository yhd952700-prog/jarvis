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
