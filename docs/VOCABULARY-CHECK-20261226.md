# VOCABULARY-CHECK 2026-12-26 词表核查

范围：enum-check / filter-check-b 已覆盖的枚举过滤端点之外，其余词表判定面（风险档、provider 诚实性、收件箱 channel/source、待确认 status）。判定走既有权威：风险档 `src/common/approval_value.risk_level_or_none`、过滤 `src/common/filter_value.enum_filter`，不另建权威。探针先实证：存量 risk_level=" HIGH " 与 "bogus" 手机远程批准直接放行、provider_mode_for("bogus")="real"。

## 真缺陷与修复
1. **远程批准风险词表绕过**：`_approval_risk_tier` 只 upper 不 strip/不判词表，存量 `" HIGH "`/`"bogus"`/list 风险档不在阻断集也不等 UNKNOWN，`_refuse_remote_approval` 放行手机批准；`remote_approvable` 提示同病（UNKNOWN 也报可远程批，与执行面矛盾）。现 `_canonical_risk` 走 approval_value 唯一权威，未知读 UNKNOWN 阻断，提示只 LOW/MEDIUM 为真。
2. **provider 诚实性未知读 real**：`provider_mode_for` 只判"不在 mock 名单"，拼错/垃圾类型（bogus/mockk/list）全读 real，可污染模型已验证标记。现只有已注册且非 mock 的类型读 real，未知一律 mock 安全默认（与 ai_provider_status 的 invalid 口径一致）。
3. **收件箱 channel/source 未知静默空**：`GET /v1/inbox/messages?channel=bogus` 回空列表与"真没有"不可分。现 enum_filter（channel: a2a/telegram/whatsapp/email；source: notification/pending_confirmation/inbound/gmail），未知 422，空=不过滤，大小写/空白归一。
4. **a3m 待确认收件箱 status 口径分裂**：未知 status 静默空；空串让 workflow 面不过滤（全集）而 pending_confirmations 面按 pending。现 enum_filter（APPROVAL_STATUSES），空=默认 pending，未知抛 ValueError，两面同口径。
5. **待确认可反复改判**：`decide_pending_confirmation` 不查当前状态，已批准可改判拒绝、垃圾存量状态可洗成批准。现只有 pending 可表态，终态/垃圾 409 A3M_ALREADY_DECIDED 零改动。

已查安全未重做：remote_access mode、vault type、account_memory scope、approvals kind（开放词表 casefold）、audit outcome/event_type（开放词表）、task_priority（TS 权威）、support tickets 状态转换（TS 权威）、a3m decision 写面词表。

## 登记残留
- 存量坏词表行读面判定不回写清洗（删/改数据待 Hughes 批）。
- 开放词表（outcome/action/event_type/kind）只判形状，不枚举。
- inbox channel 词表为 feed 实际产生集；新渠道接线时同轮扩 INBOX_CHANNELS。
