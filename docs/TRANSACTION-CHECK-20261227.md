# TRANSACTION-CHECK 2026-12-27（事务核查）

范围：手写 BEGIN IMMEDIATE 事务残留面；sqlite-check（_tx）、
database/storage 已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一权威 `src/common/transaction_value.py`：
`rollback_quietly`，只回滚真开着的事务、永不抛）：
1. COMMIT 后再 raise（paperclip view 构建、scheduler signal_cancel）
   时 except 裸 `ROLLBACK` 抛 OperationalError 掩盖原错。现
   reminders/local_scheduler/paperclip 全部回滚点委托判定。
2. confirm consume 只捕 Exception：KeyboardInterrupt 后长连接
   留开事务（探针 in_transaction=True）。现 BaseException 回滚。
3. rollback_quietly 垃圾连接（None/容器/无形状） no-op 不二次崩。

验证：守卫先红 3 后绿 4 passed；回归 reminders+paperclip
27 passed 1 skipped 2 红为 --noconftest 缺 AUDIT_DB_PATH 环境，
补 env 后 1 红为夜间 digest 时间相关既有面；ruff F,E9 净。
终态以 CI 为准。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机。
