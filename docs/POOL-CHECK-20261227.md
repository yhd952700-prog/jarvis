# POOL-CHECK 2026-12-27

范围：pool 残留面——双引擎 pool.bounds 契约 envelope/build/unwrap/transport/sidecar、bounded_workers 输入/verdict、桌面/修复 UI 事件队列；pool-sweep 首批（worker 钳制、chat/voice/export 队列）已判定面未重做。rate_limiter idle lanes 由 lane 槽数逻辑有界、export_pool 内队列由 max_queue 门控，未动。

真缺陷（探针实证）与修复（判定唯一权威 src/common/pool_bounds.py，委托 failure_value）：
1. bounded_workers(float inf) OverflowError 崩；cap/default 容器崩、<=0 照进 TS；篡改 verdict workers 超 cap 照收铸无界池、非映射 verdict 崩。现 cap/default 只认 >=1 真整数、value 转换补 OverflowError、verdict 只认 [1,cap]。
2. envelope 容器 space repr（含 secret）进 IPC、十万字照收。现判定有界单 token，垃圾读 global_legacy。
3. build unhashable method 崩、未知 method 回吐、裸串 params 崩、secret 键 params 原样进请求。现判定 fail-closed 中性报错，secret 键丢弃。
4. unwrap 非映射崩、容器 error repr 回吐、refusal params secret 骑行。现判定中性兜底，真拒绝仍 typed。
5. transport/sidecar 异常原文（含 secret）回吐、非 callable、非映射 outcome 崩、容器 space/method/params 骑行 sidecar。现只留类型名，垃圾信封零触达 sidecar，malformed fail-closed。
6. 桌面 events / 修复 _queue 无界队列，消费停摆时 status/tray 事件无界攒内存。现 BoundedDropOldestQueue（256/64，满丢最旧留最新，生产者不阻塞）。

验证：守卫 tests/test_pool_check_20261227.py 先红 5 后绿 5；双引擎 pool 回归 3 passed（--noconftest 高载标注，终态以 CI 为准）；pool_sweep 稀疏树缺模块/常驻 sidecar 不可用红为 stash 前后同红既有环境。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机桌面队列、真 sidecar 判定。
