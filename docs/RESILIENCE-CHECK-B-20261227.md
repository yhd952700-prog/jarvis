# RESILIENCE-CHECK-B 2026-12-27

范围：韧性续批残留面。首批（2026-12-26）fallback/rate/retry
配置、bulkhead 槽、config 副本已判定不重做；本批查 async 面、
装饰器接线、错误构造面。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/resilience_value.py`，
circuit 面委托之，不另立副本）：

1. **async 假成功**：同步韧性模式从不 await，async 目标返回
   未 await 的协程被计成功——fallback 不触发、retry 不重试、
   bulkhead 槽在工作运行前释放、降级链报 full 成功、retry
   condition/listener async 照收。现 `callable_func`/
   `callable_list`/`callable_or_none` 只认同步 callable
   （async 函数/partial/async `__call__` 全拒，TypeError/
   ValueError 接线错），覆盖 fallback 主/链/装饰器、降级
   handler、retry 目标/condition、bulkhead、circuit
   （`circuit_value.callable_func`/`listener` 委托）、rate
   装饰器、状态 listener；不计数、不占槽。
2. **同步返回协程假成功**：`reject_awaitable` 关闭协程并拒
   （fallback 主、retry 目标不重试不掩盖为
   MaxRetriesExceededError、bulkhead 释放槽记失败、circuit
   core、rate wrapper）；fallback 链/降级 handler 返回协程
   关闭后继续下一级；retry condition 返回协程关闭读
   not-True；listener 返回协程关闭。
3. **fallback 装饰器非 callable 静默包装**：现装饰时即
   TypeError（与其余模式一致）。
4. **错误构造 repr 骑行**：BulkheadFullError/
   CircuitOpenError/RateLimitExceededError 的 name/message
   容器 repr（含 secret）原样进 str（circuit 旧码用未清洗
   name 拼消息）；MaxRetriesExceededError attempts 垃圾、
   last_exception 垃圾照收。现 name/message 只认有界单行
   文本、垃圾读默认，attempts 计数判定，last_exception
   只认 Exception 实例；合法形状契约不变。

验证：守卫先红 3 后绿 3，见
`tests/test_resilience_check_b_20261227.py`；首批守卫同跑
9 passed（`--noconftest` 高载标注，终态以 CI 为准）；
comprehensive 41 passed / 13 红为本机 sidecar 不可用致
circuit 阈值判定 fail-closed 的既有环境面；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；async 目标须走 async 专用路径，
本批只拒不假执行；circuit 同步返回协程经 pybreaker 计
一次失败（接线错可见，不假成功）。
