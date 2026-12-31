# FALLBACK-CHECK-B 2026-12-27

范围：fallback 续批残留面。首批（2026-12-26）已判定降级链/
规则/结果/连通性/本地模型形状，RoutingRequest 估算字段后由
router-check 判定——不重做；本批查存量/构造后篡改形状：
负载与轮询计数、模型与请求字段、统计回吐。探针先实证，
判定扩唯一权威 `src/common/fallback_value.py`
（`counter_or_none/counter_or_zero/benchmark_or_default/
label_or_none`），router 消费面统一走判定。

真缺陷与修复：

1. **篡改负载计数崩/抢选**：字符串/容器/None 计数让
   least-loaded 排序 TypeError 崩主路，负数计数冒充最闲
   抢选，NaN/bool/天文计数骑行进 metadata。现垃圾计数按
   最忙处置（不抢选），选中写回判定整数，record 递减
   判定后归零不崩；计数表本身非 dict 时重置。
2. **篡改轮询计数崩**：字符串/NaN/None 计数 `%` 崩，
   负数/bool 错位。现判定归零重起，封顶回绕。
3. **统计面垃圾骑行**：`get_stats` 原样回吐计数表
   （容器 secret、元组键全骑行），篡改模型表/熔断表/
   默认策略崩 stats 与 repr。现只出判定条目，垃圾丢弃，
   默认策略篡改读 balanced。
4. **篡改模型形状崩整表/假开闸**：benchmarks 非 dict 或
   值字符串崩过滤/评分/降级排序，context 字符串崩比较，
   tier 容器 unhashable 崩，status 字符串 "active" 冒充
   激活被选，model_id 容器崩，模型表垃圾值崩 route，
   熔断器垃圾对象崩过滤与记账。现逐模型 fail-closed
   跳过（能力/上下文/status/id 不合格），benchmark/tier
   垃圾读默认，熔断器不可调用/异常按不放行处置。
5. **构造后篡改请求绕判定**：task_type/caps/context/
   max_cost/min_quality 构造后改写可崩 route 或让
   NaN 上限静默消失。现 route/get_fallback 入口重跑
   请求判定（router_value 唯一权威），垃圾中性
   ValueError 零回吐；非 RoutingRequest 同口径。
6. **pinned rule_name 容器骑行**：规则 action 的
   rule_name 容器 repr（含 secret）进 reason 与
   metadata。现只认有界标签，垃圾读 unknown。

验证：守卫 `tests/test_fallback_check_b_20261227.py`
先红 6 后绿 6 passed；回归首批 fallback 守卫 + 本批
12 passed，router-check 四批 19 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真模型结算。
