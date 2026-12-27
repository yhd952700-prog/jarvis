# HEARTBEAT-CHECK 2026-12-27

范围：心跳残留面——设备心跳超时/last_seen/绑定
（`gateway/device_connection.py`）、例程触发心跳与就绪读面
（`tasks/routines.py` + `gateway/health.py`）、SSE stream
heartbeat（`kernels/event`）。leader/fence/expiry/socket/
coordination 已覆盖面未重做。探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/heartbeat_value.py`，
epoch 判定委托 `timestamp_value`）

1. **超时检测可被 env 关掉**：`JARVIS_DEVICE_HEARTBEAT_TIMEOUT_SECONDS=inf`
   或 `1e308` 让心跳超时永不触发。现垃圾/非有限读默认 300，
   钳 [60, 86400]。
2. **last_seen 垃圾假在线/崩**：inf/NaN 永假在线、bool 读
   1.0、天文 int OverflowError 崩评估。现全读无信号；
   relay 候选同判定。
3. **relay 表一条坏行拖垮整表**：缺 relay_device_id 的首行
   让整表 last_seen 读空。现逐行判定跳过。
4. **容器身份 repr 骑行**：容器 agent_id/space_id/bound_by
   以 repr 进绑定，裸串 employee_bindings 逐字拆，非 dict
   device 崩。现只认真单行文本。
5. **垃圾 now 写进状态**：note/evaluate 的 NaN/inf/容器 now
   原样落 connection_changed_at。现读墙钟。
6. **例程心跳毒化就绪探针**：moment NaN、容器 routine_id/
   status repr 落心跳，篡改 fired_count 字符串崩记录；
   就绪读面 bool/NaN 冒充已触发、容器 status repr 回吐。
   现写面与读面同判定，计数只认真 int 非负封顶。
7. **SSE 心跳**：bool 读 1ms 忙循环、天文 int float() 崩。
   现委托判定，垃圾读默认 15000，数值串旧契约保留。

## 验证

守卫 `tests/test_heartbeat_check_guards.py` 先红 6 后绿 7；
回归 device_disconnect + event_stream_space + 守卫
14 passed、1 failed + 6 errors 为既有环境缺件
（`error_types` 等 sparse 缺失，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只跳过不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真设备心跳。
