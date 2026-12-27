# SQLITE-CHECK 2026-12-27（数据库续核查）

范围：sqlite 残留面；database-check 已覆盖面不重做。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/database_value.py`：
`connection_or_raise` / `connect_kwargs_or_raise`）：
1. `connect_no_mmap` 的 `**connect_kwargs` 未判定：`uri="false"`
   真值启用 URI `?mode=` 解析，垃圾 isolation_level/detect_types/
   factory/cached_statements/autocommit 裸崩或强转。现 sidecar 前
   全判定，未知 kwarg 中性拒绝不回吐。
2. `SqliteTxMixin._tx` 缺 `_lock` 裸 AttributeError、垃圾连接
   rollback 掩盖原错、嵌套事务回滚外层、KeyboardInterrupt 不
   回滚留开事务。现缺锁自建（同 close）、垃圾锁/连接判定、嵌套
   BEGIN 前拒绝外层存活、BaseException 回滚。
3. `is_sqlite_file` 打开 FIFO 挂死。现只认普通文件。
4. `ensure_column` 垃圾 PRAGMA 行 IndexError、缺表裸
   OperationalError。现行形状判定（sqlite3.Row 兼容）、缺表中性
   ValueError。
5. `journal_mode` 垃圾 conn 裸崩、path-connect 未设 path 裸
   AttributeError。现判定。

验证：守卫先红（3 失败 + FIFO 挂死）后绿 6 passed；database
守卫合跑 13 passed；相关回归 20 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 sidecar 全流程（本地缺
portalocker）、Windows 真机。
