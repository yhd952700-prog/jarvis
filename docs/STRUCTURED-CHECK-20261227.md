# STRUCTURED-CHECK-20261227
范围：structured_output 残留面（篡改/model 分类/run 结果）；plan-check-c 已判定包装/evil/inputs/界/prompt 未重做，探针先实证。
真缺陷（判定扩唯一权威 planner_value.plan_model_kind/plan_usage_requests_or_none）：
1. 校验后篡改 name/inputs 容器照读照 dump、匹配 space_id 属性留存。现 validate_assignment + scope 属性清 None。
2. 垃圾 model（dict/int/bool/list/超长串）标 external 假外部。现 invalid，build 前拒。
3. run_plan_agent expected 垃圾仍先跑模型。现跑前判定零调用。
4. result.output 非 TaskPlan 崩、usage.requests 垃圾/负/bool 原样回。现全判定 fail-closed。
5. agent 异常原文（含 secret）外抛。现只留类型名。
验证：守卫红5绿5；回归 structured+plan-c+validator 37 passed/2 skipped/3 红 stash 对照既有（--noconftest 高载标注）；ruff F,E9 净。
残留：存量坏行不删。未验：CI 终态、全量 conftest、常驻旧树、真 pydantic-ai/真模型、Windows 真机。
