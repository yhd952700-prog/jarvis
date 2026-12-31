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

## 续批 b（2026-12-27）

范围：激活残留面——状态门、一次性码助手、存量账号行、
邀请落盘假成功；首批与 token-check-c 已判定面未重做。

真缺陷（探针先红 6）：

- 停用/垃圾状态账号持活码 verify+consume 直接变 active，
  停用被激活码绕过。现只 pending/active 可激活。
- `generate_code` 容器/天文前缀 repr 骑进交给被邀请人的码；
  `hash_code` 容器码哈希 repr、空码哈希空串、容器 key 崩。
  现判定归 `invite_value`（前缀/码文/key），垃圾拒绝哈希。
- 存量行 `depth=inf` 加载 OverflowError 崩、bool depth 读 1、
  负 epoch 骑行、容器 recovery_hash/文本字段 repr（含 secret）
  落盘；篡改节点 `to_record` 崩/裸串权限逐字拆。现读写双面
  全判定清洗，recovery_hash 同 sha256 形状。
- `grant/revoke_decision` None/int 崩、dict 按键放行。现判定
  集合或 deny。
- 成员邀请/自助注册/重发/消费落盘失败照报成功并发码
  （`_store_account` 返回值被丢）。现回滚内存半账号、
  码不外发/不消费、503 中性报错。

验证：守卫先红 6 后绿 6；回归 invite 两批+identity/account/
owner/member/token-c/webhook 102 passed（--noconftest 高载
标注，终态以 CI 为准）；旧 invite 守卫 stub 按真契约改
`_persist_account` 返回 True。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；恢复码轮换/消费等其它
`_persist_account` 调用面未在本批改。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号邀请。
