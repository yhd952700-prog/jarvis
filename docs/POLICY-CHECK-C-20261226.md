# POLICY-CHECK-C 20261226 策略核查残留面

判定扩入既有唯一权威 `src/common/policy_value.py`
（mapping_or_empty/scope_set/pending_seq_or_none）。
policy-check/policy-check-b 已覆盖 policy_value 形状、policy
kernel/enforcement/retention/selfmod 路径，本批查网关 policy
待确认队列+写门、update_policy 契约形状。探针先实证。

真缺陷与修复：
1. **待确认队列垃圾崩/骑行**：event/details 非 dict、action/
   correlation 容器让审批中心崩；seq dict repr 成
   `pending:{'x': 1}`；risk 列表骑行。现行/细节判定、action
   只认文本、seq 只认真非负整数、risk 归一 UNKNOWN、来源/
   规则/主体单行有界、blocked_at 有限数。
2. **裸串 grant 覆盖单字动作**：grant.actions="kernel.write"
   逐字覆盖 action="k"，待确认卡被藏。现裸串是一个动作。
3. **拒绝读面崩**：details 非 dict 崩。现判定读空。
4. **写门假值放行/崩**：is_root="false" 真值读 root 放行写；
   held_scopes 抛错穿透（文档称 fail-closed）。现只认真 True、
   裸串一个 scope、全程 fail-closed。
5. **update_policy 契约形状**：envelope_space_id 容器 repr 成
   桶名；method 列表/params 裸串未类型化崩；unwrap 非 dict/
   error 非 dict AttributeError；sidecar outcome 垃圾 TypeError。
   现容器读 global 桶、垃圾一律类型化契约拒绝 fail-closed。

验证：守卫先红 6 后绿 6；回归 pending/update-policy/policy
守卫 39 passed + 3 pending 红为 --noconftest 既有（stash 对照
同红，审计 DB 环境）；ruff F,E9 净（见 journal）。
残留：存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真 TS core。
