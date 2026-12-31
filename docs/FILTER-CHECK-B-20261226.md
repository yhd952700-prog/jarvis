# FILTER-CHECK-B 2026-12-26 过滤核查续

范围：query-check-b 残留（未知 status 静默空列表、Query 过滤参数判定未收敛）+ 其余枚举/文本/时间窗过滤面。判定走既有唯一权威 `src/common/filter_value.py`（enum_filter/normalize_filter_text，新增 filter_time_window），不另建权威。探针先实证：visible_approvals status=bogus 静默回 []、inbox channel="" 筛空、audit NaN/倒置时间窗静默空。先例：scheduler jobs 未知 status 422 不静默空。

## 真缺陷与修复
1. **未知枚举过滤静默空列表**（与"真没有"不可分）：审批 status（visible_approvals 本体抛 ValueError，/v1/approvals 与审批中心映射 422，kind 大小写/空白归一）、身份 kind/status/scope（human/agent/service、active/suspended/deactivated、L0..L7，两端点）、收件箱分诊 status（active+五态）/category（CATEGORIES+calendar_conflict）、workflow runs status（RUN_STATUSES）、权限中心 approval-requests status（五态，agent/session 空=不过滤）、Gmail/WhatsApp 草稿 status（大小写/空白归一，空回默认 draft，原样 " Draft " 曾 422 与其余枚举面不一致）。空/空白一律=不过滤，大小写/空白归一到规范拼写。
2. **超长过滤文本未捕获 ValueError 变 500**：上述 handler 的 normalize/enum 判定统一映射 422（invalid_filter/invalid_status），不再 500。
3. **inbox channel/source 空串筛空**：空/空白=不过滤，大小写/空白归一（存量值同 casefold 比），超长 422。
4. **审计/事件时间窗垃圾静默空**：新权威 filter_time_window——NaN/inf/非数/倒置（since>until）抛 ValueError 映射 422；_read_events 本体同判定（文本过滤空=不过滤、outcome casefold、超长拒绝），内部调用方同走。负数有限界保留（epoch 前）。

已查安全未重做：tasks/plans/scheduler/connect_apps status 已 enum_filter；support tickets 未知状态 store 校验 422；account_memory scope 已 400；a3m export types 未知记 notes；company_space records kind 存量判定；query/filter/sort/pagination 既有权威。

## 登记残留
- 其余 Query 字符串参数逐个 max_length 未收敛（改签名漂移 openapi，另批同轮再生）；handler 判定已封顶 1024。
- outcome/action/event_type/kind 等开放词表不枚举（新值合法），只判形状。
- 存量坏行不回写清洗。
