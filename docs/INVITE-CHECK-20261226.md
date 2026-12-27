# 邀请核查 2026-12-26

范围：owner 邀请成员 + 激活码生命周期
（create_member_account / verify / consume / issue_activation_code，
kernels/identity）。a2a 邀请链接 token-check-c 已覆盖不重做；
owner 旗标 owner-check/b 不重做。

## 真缺陷（探针先红 4）

- `consume_activation_code` 只查账号存在：无码、已删除、已过期
  账号裸消费直接变 active，绕过 verify。
- 存量 `activation_attempts` 为字符串时 verify 比较崩 TypeError；
  bool/负数/浮点照收，`from_record` 的 `int(-100)` 还多给
  100 次尝试。
- `issue_activation_code` 目标未归一：管理检查内部归一通过后，
  `self._accounts[target]` 原样查字典 KeyError 崩。
- 存量 `activation_hash`/`activation_expires_at` 容器经 `str()`
  repr 落进记录骑行。

## 修复

判定归新唯一权威 `src/common/invite_value.py`：哈希只认
`sha256:<64hex>`、过期只认可解析 ISO、尝试次数只认
`0..cap` 真 int，存量垃圾读无码/已过期/次数耗尽 fail-closed。
consume 必须有活码（哈希在、未删除、未过期）才激活且只消费
一次；issue 先归一 actor/target。

## 验证

守卫先红 4 后绿 4；回归 invite+token-c+identity persistence
45 passed（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、真账号邀请。
