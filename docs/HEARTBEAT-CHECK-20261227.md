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

## 续批 b（2026-12-27）

范围：心跳残留面——事件循环停滞看门狗（`gateway/main.py`
LoopStallWatchdog）、服务心跳间隔指标（`observability/metrics.py`）、
死亡报告心跳字段（`observability/death_report.py`）。首批设备/
例程/SSE 已判定面未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/heartbeat_value.py`：
stall_threshold_seconds/stall_max_dumps/heartbeat_wall_or_none/
heartbeat_age_seconds/heartbeat_interval_seconds）

1. **看门狗可被关掉/崩**：threshold=inf 永不报停滞、NaN 判定
   全假、容器崩 last_heartbeat 与看护线程、bool 读 1 秒、
   负/零永停滞；max_dumps 容器/天文照收。现垃圾读默认 15 秒
   钳 [1,3600]，max_dumps 只认真 int 钳 [0,100]。
2. **篡改 _beat_wall 假 ok/崩**：inf 年龄读 0 假 ok、NaN/容器
   localtime 崩、bool 读 1970。现垃圾读 unknown 三 None。
3. **心跳间隔指标毒化告警面**：篡改 _last_heartbeat inf/nan
   使间隔 -inf/nan、容器/天文崩、bool 读天文间隔。现判定
   epoch，垃圾读 0 并重置基准自愈，间隔钳界。
4. **死亡报告容器 repr 骑行**：sample at/ready/probe 与显式
   at/content/source 容器以 repr（含 secret）进报告与摘要；
   diagnose 心跳年龄容器崩、inf/nan/bool/负照进证据。现全
   判定文本/年龄，ready 只认真 bool，真值保留。

验证：守卫 `tests/test_heartbeat_check_b_guards.py` 先红 6
后绿 6，首批守卫同跑共 13 passed；回归 death_report +
close_reopen2 35 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真停滞转储。
