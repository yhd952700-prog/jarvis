# 限额核查 2026-12-27（残留面）

范围：Resource Kernel 配额身份/元数据/篡改桶面。首批
limit-check-20261226 已覆盖 a3s/a2a/routines/advanced token，
quota-sweep-b 已覆盖配额数值判定，budget/throttle/alert
已判定面未重做，探针先实证。

## 真缺陷

- 容器 owner 创建配额：先部分写入配额行，再在 owner
  索引 unhashable 崩，含 secret 的坏行留在表里，usage
  还回吐容器 owner。
- metadata/purpose 含 secret 键原样存入配额/分配。
- 垃圾 scope/resource_type `.value` 崩；unhashable
  allocation_id/owner 崩 commit/release/get_all。
- 篡改 used 桶（容器）崩 account_spend/release，
  usage 回吐容器 used。

## 修复

- 唯一权威 `src/common/limit_value.py` 扩
  `judged_quota_owner`（委托 open 文本权威）、
  `judged_quota_metadata`（委托 log judged_jsonable，
  secret 键丢弃）、`judged_quota_purpose`。
- create/Quota 构造写前全判定，垃圾身份/范围/类型
  中性 ValueError 零写入；读面垃圾过滤读空/None/False；
  allocate 锁内复判桶；account/release 篡改桶
  fail-closed 不崩；usage 只回判定数值、跳过坏身份行。

残留：存量坏行只跳过不回写不删（Hughes 已批删坏行，
须备份+清单+CI 绿轮，本线未删数据）。

## 验证

守卫 `tests/test_limit_check_20261227.py` 先红 5 后绿
6 passed；回归 quota-sweep-b+quota-accounting+resource
+limit-20261226 共 39 passed，7 红为 --noconftest 缺
AUDIT_DB_PATH 环境（conftest 本应重定向），与本批无关，
高载标注，终态以 CI 为准。ruff F,E9 与 premerge-gate
见 journal。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机。
