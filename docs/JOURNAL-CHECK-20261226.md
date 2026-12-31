# JOURNAL-CHECK 2026-12-26 日志核查

范围：执行 journal（`ExecutionJournal` 事件/幂等账本/检查点/
恢复扫描）、bootstrap 日志、结构化日志、日志保留设置/清理
写面与存量行读面。审计链判定归其既有权威、mascot Event 形状
归 mascot_value，不重做。已查安全未重做：append-only 立即
commit、检查点水位重放比对、幂等 INSERT OR IGNORE 原子占坑、
保留清理只删轮转备份不删活动日志、日志脱敏 formatter。

## 真缺陷与修复（新唯一权威 src/common/journal_value.py）

1. **执行 journal 写面无判定**：list execution_id/event_type
   sqlite 绑参崩；空 execution/event 身份落盘；万字换行
   task_name 骑行；payload 以 `default=str` 存 set/object
   repr 且无界（20 万字实证）。现 execution_id token（拒
   `::`，旧幂等键格式不变且无歧义——`a::b`+`c` 与
   `a`+`b::c` 旧碰撞实证）、event_type token、task_name
   单行 ≤1000、payload JSON 原生有界映射（拒 NaN/set/repr、
   总量 ≤64KiB），非法 ValueError 不落半行。幂等 claim/
   remember 同判定，空 key 不再可占，坏 key 读缺失/False。
2. **存量坏行骑行进恢复**：payload JSON list 原样读成 list
   （类型谎报）、blob task_name 进 completed 集与恢复扫描、
   非字符串 ts 骑行。现读面清洗：坏身份/事件行跳过、
   payload 恒 dict、task_name 只认合法单行、ts 有界字符串。
   `derive_state` 垃圾 event_type 不再 AttributeError 崩。
3. **检查点/恢复参数垃圾**：`interval=True/1.5/NaN` 照收或
   静默不落、`interval="x"` TypeError 崩、`force="false"`
   真值强制、`older_than_seconds="x"` 崩/NaN 静默误过滤、
   存量检查点行垃圾字段原样读成对象。现 interval 真整数
   1..1e6、force 只认真 bool、total_expected 有界、age
   有限非负、存量检查点行形状非法抛 CheckpointCorruptError
   fail-closed（不冒充缺失、不静默续跑）。
4. **bootstrap 日志伪造行**：event/key 换行注入伪造
   `evt=forged` 行、值无界（10 万字实证）、
   `read_bootstrap_log(0/-1)` 返回整文件。现 event token
   （垃圾读 invalid）、key token、值单行有界 2000、
   max_lines 钳制 0..1000（0/负读空）。
5. **结构化日志保留字段可冒充**：调用方 fields 覆盖
   level/ts/logger（`level=FAKE ts=0 logger=spoof` 实证）、
   垃圾 exc_info 崩 emit、list name/垃圾 level 崩构造。
   现保留字段恒为真值、exc_info 只认真三元组且失败不崩、
   name/level 判定、msg/字符串字段单行有界。
6. **保留设置写面强转**：`save_retention_limits` 把
   bool/float/str 强转落盘、10**30 上限照存；
   `prune_log_retention` 垃圾 days/now TypeError 崩或 NaN
   报告。现 days 真整数 0..3650、bytes 0..1TiB（与网关
   界一致）、now 有限 epoch 带宽，非法 ValueError；存量
   设置文件超界值读默认不骑行。

## 验证
新测 tests/test_journal_check_20261226.py 先红（权威缺失）
后绿 6；回归 journal+recovery+structured+retention
45 passed（AUDIT_DB_PATH 临时，--noconftest 主机高载如实
标注，终态以 CI 为准）。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
journal 无压缩/归档策略既有局限未动；RotatingTextWriter
构造参数强转不在本批。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复。
