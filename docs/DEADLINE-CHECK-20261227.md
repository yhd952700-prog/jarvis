# DEADLINE-CHECK 20261227
截止残留面核查：workflow agent 截止、gateway _await_settled、RSS 拉取总时限、
本机证明 IPC 截止、GDPR 数据主体请求截止推导。timeout/clock/ttl/lease/
heartbeat/scheduler/atomic_write 已覆盖面不重做。
新唯一权威 src/common/deadline_value.py（委托 timestamp/clock 判定）：
wait_seconds_or_default / monotonic_deadline / wall_deadline /
epoch_deadline_or_none / derived_epoch_deadline。
真缺陷：int(timeout) NaN/inf 崩、1e308 天文截止；max(0,timeout) 串/容器崩、
inf 永等；RSS/IPC 同类；GDPR 容器 submitted_at 崩、容器/"false"/inf
deadline 照存永不逾期。现垃圾读安全默认/回落墙钟推导，截止有界有限。
守卫 tests/test_deadline_check_20261227.py 先红后绿 5 passed。
回归 deadline+timeout+compliance 15 passed 1 红为 sparse 树缺 sidecar
既有环境（stash 前后同证，--noconftest 高载标注，CI 终态为准）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。存量坏行不回写待 Hughes 批。
