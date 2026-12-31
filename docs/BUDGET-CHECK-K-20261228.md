# BUDGET-CHECK-K 2026-12-28

预算残留影子字段形状；首批/a-j、redteam 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/budget_value.py`（新增 `shadow_fields_or_none`，影子折叠委托 `audit_value._shadow_fields`，内部三处旧导入删除改走同一入口），不另立副本。24 家嘲讽常开到变态真狠，本批还账点：字段换个全角拼写用量就清零、策略回默认、整表读空。

## 真缺陷与修复

1. **影子 policy/usage 被忽略**：`ｃｏｓｔ_limit=0` 读默认 $5、`ｃａｌｌｓ=999` 读 0（用量清零 fail-open）。现 policy/usage/entry/task-entry/patch/快照/bucket 全走影子字段判定；exact+shadow 冲突：patch 拒绝、usage 毒化（哨兵计数/费用、cost_complete=False）、entry 毒化、顶层冲突整表不可读 fail-closed。
2. **影子顶层整表读空**：`ｅｍｐｌｏｙｅｅｓ` 读 `{}`，下一次写覆盖全部预算。现顶层影子判定，冲突抛 BudgetStoreError。
3. **非 dict 行原样落盘**：secret 字符串/含 api_key 列表行每次写 verbatim 保留。现清洗为空 entry（键保留，不删行），secret 不再落盘。
4. **cost_complete 垃圾读完整**：`"garbage"` 经 parse_bool 默认读 True。现缺席读完整、present 垃圾读不完整；_evaluate/record 同口径。
5. **影子快照结算清零**：`ｃａｌｌｓ/ｔｏｔａｌ_tokens/ｍｏｄｅｌ` 被忽略读 0 费用完整。现快照/bucket 影子判定，冲突读不完整+未知调用，影子未定价调用如实计数。
6. **_evaluate 垃圾崩**：`calls_limit="garbage"` int() 崩、NaN 上限、垃圾 warn_ratio。现 policy/usage 先判定（冲突毒化、垃圾策略回默认），不崩不放行。
7. **summary 漏未配置暂停行**：无 policy 行被跳过，默认上限已暂停的员工不在总览。现纳入判定，影子名/任务去重；影子任务键查找同员工口径（两行歧义 fail-closed，require 转 BudgetExceeded）。

## 验证

守卫 `tests/test_budget_check_k_20261228.py` 7 passed；窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据；非 dict 行内容清洗为空 entry 属既有 extra-key 清洗口径，行键保留）。部署注意：影子字段今后即该字段，exact+shadow 冲突今后拒绝/毒化/整表不可读。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真结算。
