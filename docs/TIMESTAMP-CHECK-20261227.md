# TIMESTAMP-CHECK 2026-12-27

范围：时间戳残留面。iso_time/date_parse/trusted_timestamp、
sla/latency/retention/purge/portable 已覆盖面未重做，探针先实证。

真缺陷与修复（新唯一权威 `src/common/timestamp_value.py`）：
1. `JARVIS_CLOCK_JUMP_THRESHOLD_SECONDS` 垃圾让 `src._time`
   导入即崩；`inf` 关掉墙钟跳变防护；`nan`/负数/0 永不重锚。
   现判定回默认 60，合法值 (0, 86400] 保留。
2. epoch 渲染助手对 inf/天文抛 OverflowError、bool 读成
   1970：`_time.epoch_local_text_or_none`、sync 适配器
   `_iso_from_epoch`（存量 inf 崩整批同步）、verification
   `_iso`、ai_management 最后活动、metrics 按日聚合
   （finite 天文崩）。现全委托 timestamp_value，垃圾读
   None/空/跳过，各面本地/UTC/零口径保留。
3. 多份 `epoch_or_none`/`finite_number` 拷贝对天文 int 在
   `float()` 处崩：capability finite_epoch（连带 expiry）、
   policy finite_number（连带 retention）、cron/journal/
   pairing。现委托 judged_epoch/judged_finite_number，
   各面原有范围带保留。
4. `local_now_iso_ms` 两次取时（秒与毫秒可跨界不一致），
   改单次取时。

验证：守卫先红 7 后绿（见 journal）。存量坏行只读面跳过
不回写（删数据待 Hughes 批）。未验：CI 终态、全量
conftest、常驻旧树、真账号（Hughes 安装后自己接通）。
