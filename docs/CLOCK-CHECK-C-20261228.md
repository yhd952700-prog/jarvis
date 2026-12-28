# CLOCK-CHECK-C 2026-12-28
残留注入时钟面未走 clock_value 唯一权威，探针实证：
- voice/session: str/抛错时钟构造/status 崩；NaN/bool/负读数骑行。现全 monotonic_reading 回落真时钟，_finite_seconds exact 判定。
- desktop/startup wait_until_ready: NaN 时钟超时永不触发死循环，str/抛错崩。现 monotonic_reading。
- avatar engine tick/expire_transient_on_restore: 抛错时钟崩、NaN 时钟 tick 抛 ValueError/expire 读 0。现注入时钟 wall_reading 回落；显式 now 垃圾仍拒绝（tick ValueError 保留）。
守卫 tests/test_clock_check_c_20261228.py 25 passed（修前 NaN 启动门死循环、voice/avatar 崩）。
存量坏行不删；CI/全量/Windows 未验。
