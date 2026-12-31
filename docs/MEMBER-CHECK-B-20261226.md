# MEMBER-CHECK-B 2026-12-26 成员核查续登记

范围：Space 成员/membership 判定面（增删查、改角色、owner 守卫、存量坏行、网关写面、可见性集合）。role-sweep 角色写面规范化、principal/owner/identity/org 既有权威、member_policy TS 判定未重做。前线 member-check 被执行风险检查拦下未做，本批续做（Hughes 执行风险默认同意）。

真缺陷与修复（新唯一权威 `src/common/member_value.py`，principal 委托 principal_names、space_id 委托 record_value、角色词表委托 company_space.roles；探针先实证）：
1. 坏 space_id 绑参崩：`add/get/list_members(['x'])` sqlite ProgrammingError。现 space_id/actor/principal 全判定，坏形状读缺失/False/Lookup/Isolation，不崩。
2. 存量影子/保留/垃圾行骑行：`' human:bob '` 行 bob 不可见、不可删、与 canonical bob 双行并存；pre-CHECK `role='OWNER'/'superuser'` 行列为成员；`role:admin` admin 行可 resolve 并加成员。现读面只认已 canonical 的 space/principal + 精确角色，坏行跳过 fail-closed 不回写不升格；Casbin 派生同口径。
3. `created_at` inf/文本骑行进网关 JSON。现有限 epoch 判定，垃圾读 0.0。
4. `required_roles='owner'` 裸串逐字拆、owner 本人被拒；全非法词表须拒绝不放宽。现裸串是一个角色，指定全非法读 `()` 拒绝。
5. owners 裸串逐字拆：`get_space(sid,'alice')` 因成员 `'a'` 可见（跨主体可见性泄漏）。现裸串是一个主体（principals_or_empty），list_spaces 同口径。
6. 最后 owner 竞态：remove/set_role/add 的 actor 与计数检查在锁外，两 owner 并发互删/互降可使 Space 无主。现检查与写入同锁，owner 计数只数 canonical 行。
7. 网关角色拼写不一致：store 接受 `' Owner '`、网关 422；坏 principal 被误报 409 membership_exists。现网关 parse_space_role 规范化、坏 principal 422。迁移回填 principal 不再 str() 化。

验证：守卫 `tests/test_member_check_b_20261226.py` 先红 4 后绿 5；成员回归见 journal（`--noconftest` 主机高载如实标注，终态以 CI 为准）。
残留：存量坏行不回写清洗（删数据待 Hughes 批）；list_members 无上限既有口径；CI 终态、全量 conftest、常驻旧树未验。
