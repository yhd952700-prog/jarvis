# DEVICE-CHECK 2026-12-27

范围：设备残留面——注册表写面（`gateway/device_registry.py`）、
断连生产者读面（`gateway/device_connection.py`）、跨设备
owner/审计/集合（`gateway/cross_device.py`）、设备会话
root/限流（`gateway/device_sessions.py`）。pairing/heartbeat/
token/session 已覆盖面未重做。探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/device_value.py`，
epoch/文本委托 heartbeat/token/pairing 判定）

1. **写面垃圾落盘**：register/bind/record/revoke 的 NaN/串/
   容器 `now` 原样存 created/last_seen/revoked；容器
   `secret_hash` 原样存。现 now 垃圾读墙钟，secret_hash
   只认 sha256 hex、垃圾 ValueError；verify 存量垃圾哈希
   不再 str() 比较；token_jtis issued_at 容器骑行同修；
   垃圾 JTI 不计吊销数。
2. **坏行拖垮整表**：心跳超时评估与多设备在线判定遇一条
   非 dict 设备行整表崩、真超时设备不跃迁。现逐行判定
   跳过。绑定重复 agent 双通知、bound_at 容器骑行同修；
   断连通知名单裸串逐字拆/容器骑行改判定去重；reason/
   source 容器骑行改人话判定；relay 在线 ID 裸串逐字拆
   成单字符假在线改只认判定 ID 集。
3. **假 owner/假审计/假可用**：`is_root="false"`/`1` 读
   Owner（可撤销他人设备）；审计 actor/details 容器 repr
   骑行（含 secret 字段）、record_event 回 `"false"` 读
   audit_recorded=True；集合 `available="false"` 读可用、
   `total="3"` 强转。现只认真 True，审计字段/详情判定
   剥敏感键与容器，total 只认真 int。
4. **假 root/限流崩**：账号节点 `is_root="false"` 读根
   主体签发设备令牌；容器 device_id 让限流 unhashable
   崩。现只认真 True + 主体判定，垃圾 ID 直接限流。
   内嵌 relay pop/存量令牌吊销的容器 ID、坏行、假真值
   计数同修。

## 验证

守卫 `tests/test_device_check_guards.py` 先红 6 后绿 6；
回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只跳过不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真设备/真 relay、
Windows 真机。
