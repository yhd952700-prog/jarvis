# 边车核查登记（2026-12-27）

范围：边车 supervisor 残留面（SidecarConfig 身份/路径/预算、
SidecarSupervisor 初始化回调、cold_start/diagnostics/last_error
读面）；dual-engine-check 的 protocol/client 已覆盖面未重做，
TS 判定核心不动。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/dual_engine_value.py`：
clean_executable/clean_fs_path/clean_budget_count，supervisor 委托）：

1. node_executable 容器/bytes/CRLF 照收并以 explicit 身份回吐，
   空串静默读 system。现只认真文本路径、无控制字符，垃圾
   ValueError 不回吐。
2. program_root/server_entry 容器/int 照存，resolve 时才裸
   TypeError 崩。现入口判定、归一 Path，str 与 PathLike 同口径。
3. max_restarts/health_probe_max_failures 天文值照收，
   effective_restart_window 读 5e19。现真 int 封顶 1000。
4. SidecarSupervisor 容器/False config 照存（False 静默默认），
   字符串回调/estop 检查照存待深处崩。现 config 只认
   SidecarConfig/None，回调只认 callable/None，TypeError。
5. cold_start_ms setter 容器/NaN/负数照存；diagnostics 篡改行
   容器原样回吐；status last_error 容器骑行。现 setter 判定，
   diagnostics 只回真文本行，last_error 经 clean_message。

验证：守卫先红 6 后绿 6（+dual-engine 守卫合计 13 passed）；
回归 node_bundle+sidecar_unavailable_503 **201 passed**；
ruff F,E9 净（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 sidecar 全流程、Windows 真机。
