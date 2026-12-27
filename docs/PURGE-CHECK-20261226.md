# PURGE-CHECK 20261226

清空残留面（permission claim/audit purge + 回填备份 purge 留痕）；
trash/retention 已覆盖面不重做。唯一权威 `src/common/purge_value.py`。

- 负 max_rows 曾钳 0 绕保留期删光新鲜终态行；现 service/store
  两层拒绝（max_rows=0 既有口径保留）。垃圾 max_rows/now 原
  TypeError/裸崩，现人话 ValueError、删前拒绝。
- 存量垃圾 ts/terminal_at（空、2020-13-45）曾按字典序当过期
  删审计/claim 证据；现 datetime() 解析不了的行 age/cap 都不
  入选不计数，垃圾行只跳过不回写（删数据待 Hughes 批）。
- finalized 空 expires_at 曾算终态可删；现须可解析且已过窗，
  count_expired_finalized 同口径。
- record_backfill_backup_purge 垃圾行/裸串/容器参数原崩、
  容器 name 可 repr 骑行审计；现判定清洗、无合法行不记。

守卫 tests/test_purge_check_20261226.py 先红 6 后绿 6；
回归 vault_claim_retention+retention_audit_backup 27 passed
（--noconftest 高载标注，CI 终态为准）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
