# 令牌核查残留 2026-12-26

范围：邀请链接令牌（a2a create/status/redeem）。token-check-b
已覆盖 JWT/bearer/配对/同步配对/设备 jtis，未重做；确认票据、
设备会话、同步配对探针已硬化，未重做。

## 真缺陷（探针先红 3/4）

- 签发接受容器/空主体与创建者（str() repr 落盘）、banana
  角色、ttl_days bool/float 截断/字符串/NaN。
- 存量 invites 容器或行垃圾崩 status（list.get / 行非 dict）；
  容器 token 被 str() 化查找。
- 存量行 extra 字段（token/approval_id/嵌套）原样骑行回吐，
  违「不二次回吐凭证」。
- used 非 bool（如 "false"）口径含糊，须 fail-closed。

## 修复

判定归唯一权威 `src/common/token_value.py` 新增
invite_role/ttl/row_clean：角色白名单 owner/admin/member/
viewer，ttl 真 int 1..90，主体/创建者有界标签；存量行白名单
清洗、extra 不骑行、used 非 bool 读无效；容器 token 不
str() 化；核销把清洗行写回摘要键，used 真落盘。

## 验证

守卫先红 3 后绿 4；回归 a2a interconnect 共 36 passed
（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；并发核销竞态
仍靠状态文件锁外两次读，未验真并发。如实未验：CI 终态、
全量 conftest、常驻旧树、真账号邀请。
