# AUDIT-CHAIN-CHECK 20261226

审计链残留面核查（audit-check a/b/c、trail、chain、privacy
已覆盖面未重做，探针先实证）。判定扩唯一权威
`src/common/chain_value.py`（canonical_dict_text）与
`src/common/audit_value.py`（sync_level/busy_timeout/db_path）。

## 真缺陷与修复

1. **canonical 非法 JSON 入链**：`hashutil.canonical_json`
   对 NaN/Infinity 写出 `{"x":NaN}` 非法 JSON 照哈希、int 键
   被强制成字符串与真字符串键碰撞、非 dict 照收。现只认有限
   JSON dict（字符串键），垃圾 ValueError；合法输入字节与旧
   口径逐字一致，已写链哈希不变。
2. **event_payload 垃圾崩**：容器/字符串 event_type、容器
   principal、NaN timestamp、非 dict/含 inf details 原
   AttributeError 或骑行。现 audit_value 判定，垃圾
   ValueError 不回吐；event_id/correlation_id=None 既定契约保留。
3. **STATE_CHANGE action 伪造**：details 的 `action` 覆盖保留
   字段进链；垃圾 action/principal/outcome/details 容器 repr
   （含敏感字段）进 warning 日志。现保留字段胜出、形状判定，
   垃圾不进链、日志只记 invalid shape。
4. **快照假成功**：`vacuum_into` 源缺失时 sqlite connect 凭空
   建空库再快照成功；busy_timeout 垃圾（字符串拼接 PRAGMA、
   NaN/负数/bool/天文）照认；容器路径崩 TypeError；level
   容器 repr 回吐。现源须是既有文件、只读打开、timeout 只认
   真 int 0..600000、路径/等级判定不回吐。

## 验证

守卫 `tests/test_audit_chain_check_20261226.py` 先红 5 后绿 5；
chain/audit-b/trail/evidence 回归同跑（`--noconftest` 高载
标注，终态以 CI 为准）。既有红如实标注：audit-check-c
mod8/mod9 为 ci16 改契约（correlation None/hash_alg 未知
可构造、验链 fail-closed）后旧守卫未跟；verify_audit_integrity
脚本缺失、chain_key login 需 conftest 的 AUDIT_DB_PATH。

## 残留

存量坏链不回写（删数据待 Hughes 批）；CI 终态、全量
conftest、常驻旧树、真账号未验。
