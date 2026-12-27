# DATABASE-CHECK 2026-12-27

范围：数据库残留面（sqlite_store 生命周期、sqlite_no_mmap 适配器
输入、tech_ops db_guard 探针输入）；storage/cache/ttl/backup/
restore/audit 已覆盖面不重做，TS 判定核心（tech-db-guard /
sqlite-no-mmap judgement）不动。探针先实证。

真缺陷与修复（新唯一权威 `src/common/database_value.py`）：
1. `is_sqlite_file` 容器/None 裸崩、int 当文件描述符读。现垃圾读 False。
2. `open_sqlite_schema` 容器路径/schema 裸崩、坏 schema 漏连接。
   现先判定、失败关连接。
3. `ensure_column` 大小写变体列裸崩 duplicate、空 DDL/垃圾标识符
   进 SQL 拼接。现标识符/DDL 判定、列名不敏感判存。
4. `SqliteCloseMixin.close` 垃圾 _conn/缺锁裸崩。现不崩恒清引用；
   `SqlitePathConnectMixin` 容器路径判定拒绝。
5. `apply_no_mmap` synchronous/busy_timeout_ms 未判定进 PRAGMA
   f-string（OFF 持久化降级、垃圾）。现 NORMAL/FULL/EXTRA +
   真 int 有界，sidecar 判定前先拒。
6. `connect_no_mmap` NaN/inf 超时、"false" check_same_thread 照收。
   现形状先判定。
7. `db_guard.query` 容器 sql/db/base_dir 裸崩 AttributeError/
   TypeError，str/bool/float cap 与 NaN/inf 超时强转进判定事实，
   文件名含 ?/# 被 URI 解析成参数。现中性 DbGuardError、形状错误
   延后判定后重抛保旧序、路径 URI 转义。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 sidecar 全流程（本地缺 portalocker，
判定 fail-closed）、Windows 真机。
