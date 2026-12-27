# POOL-CHECK-B 2026-12-27

范围：池残留面 AgentPool / ExportPool / ConnectionPool；pool bounds 契约、export 队列界、halt、employee 已判定面未重做，探针先实证。

真缺陷与修复（判定唯一权威 agent_value / semaphore_value / halt_value）：
1. AgentPool 同名员工覆盖活员工；evil name 属性崩且 secret 外抛；篡改注册行 secret dict 读回当员工。现重名不覆盖、名字判定不崩、读面名字须与键一致。
2. 分派任务行 secret 活别名骑行；并行结果 secret/容器原样回。现 plain-dict 清洗副本，垃圾结果中性 error 行；分派只给真员工。
3. ExportPool 篡改 _tasks/_workers/_counter/_lock 崩，_shutdown="false" 真值致 worker 永不拉起 run 超时，bound 属性读垃圾。现内部形状全判定重建，shutdown 只认真 True，属性垃圾读 fail-closed。
4. ConnectionPool 篡改 _lock 崩 acquire/release。现 lock 判定重建。

验证：守卫 tests/test_pool_check_b_20261227.py 先红 4 后绿 4；窄回归 pool/employee/lifecycle/halt/semaphore/timeout 44 passed / 1 红为既有环境红（bounded_workers inf 在真 sidecar 下回 default 4、守卫期望 1，stash 前后同红，TS 判定 invalid→fallback 为既有口径未动；--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
