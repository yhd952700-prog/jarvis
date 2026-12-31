# PATROL-CHECK 2026-12-27

巡检残留面：双引擎 content-patrol 契约
`src/dual_engine/content_patrol.py` envelope/build/unwrap/
client/sidecar/judge。bot_patrol（monitor-check-c）、
watch/monitor 已判定面未重做，TS 判定核心不动。

探针实证真缺陷：容器 space `str()` repr（含 secret）进 IPC
信封、十万字 space 照收；unhashable method 崩、未知 method
回吐、裸串 params 崩、secret 键 params 原样进请求；非映射
response 崩、容器 error name/message/reason repr 回吐、拒绝
params secret 骑行；transport/sidecar 异常原文回吐；垃圾信封
骑行 sidecar、非映射 outcome 崩；judge 裸串 params 崩。

修复：判定扩唯一权威 `src/common/monitor_value.py`
（judged_patrol_space/method/params、patrol_error_parts，
委托 failure_value 不另立副本），契约全面委托 fail-closed，
垃圾信封零触达 sidecar，异常只留类型名，typed TS 拒绝仍
typed 带 reason。

验证：守卫 `tests/test_patrol_check_20261227.py` 先红 6
后绿 7；回归 dual content/bot patrol + monitor 三批
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
