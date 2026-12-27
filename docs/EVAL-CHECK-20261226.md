# EVAL-CHECK 20261226

评估核查残留面（quality-check 已覆盖 employee_quality/eval_report，
router-check 已覆盖 routing_quality，gate 已覆盖；本批不重做）：
`src/evaluation/llm_eval.py` 账本 scope/字段/存量汇总行、
`MetricAggregator` 入口/读面、`src/benchmarks/sizing.py` 计数与
estimate 回显、`src/mlops/evaluator.py` 实验身份。探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/eval_value.py`）

身份/分数判定委托 `quality_value`，TS 核心评估判定不动。

1. **可见 scope 裸串放大**：`visible_space_ids="alice"` 逐字拆成
   a/l/i/c/e，汇总跨 Space 进结果。现裸串是一个 Space，垃圾条目
   丢弃去重封顶，显式 scope 无合法 id 读零行不放大到全部。
2. **容器身份/字段 repr 落账**：`record_score` 容器 space_id 被
   `str()` 成 repr 成为账本身份，dataset/model/actor 容器 repr
   照存。现 space 判定为空走 TS require_space fail-closed，
   字段只认真文本、容器读空、代理字符读空。
3. **汇总垃圾 scope/存量坏行**：容器 space_id repr 匹配、存量
   metric 空/value 非有限使汇总崩或骑行。现垃圾 scope 零行且
   不回吐容器，坏组跳过。
4. **聚合器垃圾入口**：NaN/字符串/bool 值、数字/空名、容器
   metadata 照收毒化后续聚合，读面 unhashable name 裸崩。现
   入口判定 fail-closed，读面 name 判定读空集。
5. **基准计数垃圾**：bool 读 1 照跑，字符串/float/NaN 裸崩，
   天文计数无界。现真 int 封顶 1,000,000；`commit_per_event`
   只有真 True；estimate 回显有限判定、瓶颈旗标只认真 True。
6. **mlops 身份骑行**：容器 experiment_id 原样回吐、None 裸崩
   AttributeError。现身份判定 fail-closed。确定性指标为既有
   设计契约未动，如实保留。

## 验证

守卫先红 6 后绿（见 journal）；回归与 ruff 见 journal，
`--noconftest` 高载标注，终态以 CI 为准。

残留：存量坏行不回写（删数据待 Hughes 批）；mlops 确定性
指标非真测量（既有契约）；CI 终态/全量 conftest/常驻旧树/
真账号未验（Hughes 安装后自己接通）。
