# ENUM-CHECK 2026-12-26 枚举核查

范围：filter-check-b 已覆盖的 status/kind/category/scope 过滤端点之外，其余枚举判定面。判定走既有唯一权威 `src/common/filter_value.py` 的 enum_filter，不另建权威。探针先实证：assignee_type=bogus 静默空列表、source_tier=bogus 静默空、scope=" " 静默变 personal 过滤、kind=secrets（拼错）群聊闸放行。

## 真缺陷与修复
1. **任务台账 assignee_type 过滤未知静默空**：`list_tasks(assignee_type="bogus")` 回空列表与"真没有"不可分，`"Employee"` 大小写不归一也空。现 enum_filter（employee/agent/bot/human/none），未知抛 LedgerError 400 invalid_assignee_type，空=不过滤。
2. **技能库 source_tier 过滤未知静默空**：`filter_records(source_tier="bogus")` 回 []。现 enum_filter（SOURCE_TIERS own/official/third_party），未知抛 ValueError，网关 list_skills 映射 422 invalid_source_tier；category 开放词表不变。
3. **长期记忆 scope 空白静默变 personal**：`list_memories(scope=" ")` 经 _normalize_scope 默认值变成 personal 过滤。现空白=不过滤（与其余枚举过滤面同口径），未知 scope 仍报错。
4. **ops 台账导出 format 未知静默 JSON**：`format=xml` 静默出 JSON。现网关 enum_filter（json/csv），未知 422 invalid_format；内部 export_drilldown 与 TS export_format 判定不变。
5. **队员任务 role/status 过滤口径不一致**：role="" 回 400、status 未知静默空列表。现两者 enum_filter（TEAM_ROLES；pending/running/awaiting_approval/done/failed/cancelled），空=不过滤，未知 400。
6. **群聊闸未知 kind fail-open**：`classify_group_message("secrets", ...)`（拼错 secret）放行进群。现只认 text 放行、approval/secret/draft/sensitive 拦、其余未知 kind 拦并说明（与未知 channel 同 fail-closed 形状）；正文密钥扫描不变。

已查安全未重做：reminders kind、vault type、tasks priority/sort_by/sort_order（台账本体 400）、记忆 scope 写面、account_memory format、account_backup mode、a3s channel、team role 写面、filter-check-b 全部端点。

## 登记残留
- 存量坏枚举行读面不回写清洗（任务 status 大小写骑行等，删/改数据待 Hughes 批）。
- outcome/action/event_type/kind 等开放词表只判形状，不枚举。
- 其余 Query 字符串逐个 max_length 未收敛（改签名漂移 openapi，另批同轮再生）；handler 判定已封顶。
