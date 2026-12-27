# MEMBER-CHECK 2026-12-27 成员残留核查登记

范围：成员残留面——小队成员 `team_members`（`src/team/store.py` SquadTaskStore）、网关成员投影 `_public_member`、ai `team_store` 队员 + `team_service` 队员模型入口。Space membership（member-check-b 20261226）、org CLI 成员（org-check 20261227）、team_reconcile（team-check 20261227）已覆盖不重做。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/member_value.py`，文本/旗标/base_url 委托 `catalog_value`，角色判定委托 `delegate_value.judged_role`）：
1. 容器骑行：小队 create/update 的 kind/name/model_id/agent_id 容器 `str()` 化（含 secret）入存储；owner 容器崩 sqlite 绑定；ensure 容器 owner 建出 repr 主体成员。现全判定有界文本（kind 64/name 128/owner 256/model 128），垃圾 ValueError 零写入、不回吐。
2. `active="false"` 真值照启用：update 写 1、网关投影读 True。现只认真 True/False/1/0，垃圾写拒绝、投影读 False。
3. 垃圾读崩：get/by_kind/by_agent/list/update 容器 id/owner ProgrammingError。现判定后干净 miss（None/[]）。
4. 存量垃圾行原样回前端：blob name、`active=2/"false"`、inf/文本 epoch、容器 model。现 `squad_member_row_out` 清洗，垃圾行跳过 fail-closed 不回写；投影 `public_member_out` 同口径，非 dict 不崩。
5. ai 队员：容器 role 错误回吐 secret、容器 agent_id 崩绑定、get 容器 role 崩、`set_member_model` 容器/带凭证 base_url/天文 model_name 照存。现判定拒绝不回吐，base_url 只认 http(s) 无凭证。
6. ai 存量行：未知 role 行列为队员、status 垃圾、`escalated="false"` 读 True、failures 负数/文本、updated_at inf/文本骑行。现 `team_member_row_out` 未知 role 跳过，其余读安全默认（idle/0/False/0.0）；`_set_member_status` 只认已知 role/status。
7. `team_service` 队员模型入口容器 role/config 崩且回吐。现 judged_role + 有界 config id，错误不回吐。

验证：守卫 `tests/test_member_check_20261227.py` 先红 7 后绿 7；回归 member-b+member+team-check+team-service-hardening 36 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge-gate 见 journal。
残留：存量坏行只跳过/清洗不回写（删数据待 Hughes 批）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
