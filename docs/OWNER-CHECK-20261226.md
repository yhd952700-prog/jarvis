# OWNER-CHECK 2026-12-26 主人核查

范围：owner/Hughes/机主判定面——审批自批例外、approvers 名单、
建公司 owner、渠道白名单 owner 身份、runtime scope owner/管理权。
role-sweep 已覆盖协作/Space 角色规范化不重做；Space 成员增删与
最后 owner 守卫、Casbin 双判、root 可决普通单已查安全未重做。

## 真缺陷与修复（新唯一权威 src/common/owner_value.py）

1. **人类主体集两份复制**：approval 与 host_command approval 各
   维护一份 `_HUMAN_PRINCIPALS`，判定口径靠注释对齐。现
   `decider_allowed` 唯一权威（空/非字符串 approver 拒绝、自批
   拒绝、human/hughes/owner 同名例外、human: 前缀归一），两处
   旧集删除。
2. **approvers 裸字符串子串命中**：存量 approvers 为字符串
   `"alice"` 时 `principal in approvers` 是子串判定，`"ali"`
   可见且可决；坏形状读空还会回落 owner 本人可决。现
   `approvers_or_none`：名单须为列表且条目皆合法 principal，
   坏形状 None fail-closed（不子串、不回落），owner/principal
   同走规范化。
3. **建公司 owner 无判定**：空 owner 建出无主公司（无 owner
   membership），`role:owner`/`human:role:admin` 建出保留名
   owner 成员（add_member 明拒、建公司面漏判的命名空间碰撞），
   list owner str() 化落盘。现 `owner_principal_or_none` 拒绝
   并抛 ValueError；legacy 迁移坏 owner 计数
   `spaces_skipped_invalid_owner` 跳过，不拖垮整批。
4. **渠道 sender str() 化**：存量白名单 None/True/list 变成员
   `"None"`/`"True"`/repr；WhatsApp `+86 138-...` 与入站
   `whatsapp:+86138...` 不等，env owner 绑了也认不出。现
   `channel_sender_or_none`：Telegram 只认 int/单 token 字符串，
   WhatsApp 统一 `whatsapp:+<digits>`，坏形状读空不入白名单。
5. **runtime scope 管理权 bool() 化**：`can_administer="false"`
   授予管理权，空白 actor/owner 造影子主人。现只认真 bool，
   actor/owner 走 owner 规范化、坏值拒绝。

## 登记残留

- 存量无主公司/保留名 owner 行不回写清洗（读面 membership
  权威不变）；存量 approvers 坏形状单 fail-closed 不可决，
  须人工修名单后重试。
- principal 大小写仍敏感（账号名口径），human 前缀大小写
  敏感为既有口径未动。
- 渠道白名单 actor 审计字段缺省写 "owner" 为既有口径未动。

验证：新测先红（权威缺失）后绿 8；回归 role/runtime-scope/
channels-closed/approval-sweep2/b06/company-space 见 journal
（--noconftest 主机高载，终态以 CI 为准）。
