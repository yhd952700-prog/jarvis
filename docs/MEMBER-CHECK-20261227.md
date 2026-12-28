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

## 续批 d（2026-12-27）双引擎成员授权契约 + 适配器残留

范围：`src/dual_engine/member_policy.py` 契约 envelope/build/unwrap/client/sidecar 形状 + `src/company_space/member_policy.py` 适配器 space/existing_role；Space membership、小队/ai 队员、policy-check 已判定面未重做，TS 判定核心未动，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/member_value.py`：judged_member_space/method/params、member_error_parts，委托 `failure_value` 不另立副本；成员授权无 global_legacy 桶）：
1. 容器 space `str()` repr（含 secret）进 sidecar IPC 信封、天文 space 照收。现只认有界单 token，垃圾 IPC 前拒绝（MissingSpaceError/503），不回吐。
2. unhashable method 崩 build、未知 method 回吐、裸串 params 崩、secret 键 params 原样进请求。现判定 fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr 回吐。现中性判定，真拒绝仍 typed。
4. transport/sidecar 异常原文（含 secret）回吐、非 callable transport、非映射 sidecar outcome 崩、容器 space/method/params 骑行 sidecar。现只留类型名，malformed fail-closed，垃圾信封零触达 sidecar；supervisor 路径改走判定 transport。
5. 适配器容器 space_id 成 repr Space、天文 existing_role 照骑 params、容器 existing_role 读 None（绕既有 owner 保护）。现 space 判定 503、existing_role 有界文本判定、垃圾 fail-closed 503 不读 None。

验证：守卫 `tests/test_member_check_d_20261227.py` 先红 5 后绿 5；回归 member 三批+双引擎 member policy+policy guards 29 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff/premerge 见 journal。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar 判定（回归含 oneshot 真核）。

## 续批 e（2026-12-27）space_guard 成员门残留

范围：`src/gateway/space_guard.py` 全部成员门（entity/agent/name/group/goal/artifact/viewer/owner-admin/agent-read-admin/assert/space-bots/existing-space/effective-scope/own-bots/principal-is-root/space-principals）；Space membership、小队/ai 队员、双引擎成员契约已判定面未重做，探针只临时目录、假 store 先实证。

真缺陷与修复（判定扩唯一权威 `src/common/member_value.py` gate 形状，principal 委托 `principal_names`）：
1. **假 root 全门绕过**：`is_root="false"`/`1` 在 entity/agent/name/group/goal/artifact/viewer/owner-admin/effective-scope/own-bots 全读 root，缺失 is_root 读不限域，垃圾 principal 在零账号树读 root。现只有真 True 是 root，垃圾 principal 非 root。
2. 容器 space/principal/agent/group `str()` repr（含 secret）作查找键，垃圾 agent id 读未绑放行，十万字/带空格 id 照收。现 present-but-garbage fail-closed，真未设（空/None）保留 legacy 口径。
3. **goal 指派隐藏**：裸串 assigned_employees 逐字拆、dict 指派/tasks dict/employees 裸串/非 dict item 全读未指派放行 space-bound goal。现裸串是一个名字，垃圾集合/行 fail-closed，回调垃圾/异常 fail-closed。
4. group refs 裸串/dict/垃圾行崩 AttributeError；artifact goals 裸串读无引用放行。现垃圾 refs/goals fail-closed 不崩。
5. 一行垃圾 membership 崩掉整个可见 Space 清单、容器 space_id `str()` 进清单。现逐行判定跳过垃圾、去重封顶。
6. require_space_context 裸串 required role 逐字拆误拒 root、垃圾 space/principal 照查；space_bots/own_bots 垃圾行崩。现 role 一词、id/principal 判定、垃圾行跳过，中性 404/403 不回吐。

验证：守卫 `tests/test_member_check_e_20261227.py` 先红 5 后绿 5；回归 member 四批+space ownership+share+group 40 passed、backend five23-25 space 负测 9 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff/premerge 见 journal。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 f（2026-12-27）影子/隐形/一致性残留

范围：成员残留影子/隐形/一致性形状；member a-e（membership/小队/ai 队员/双引擎契约/space_guard 门）已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/member_value.py`（影子折叠委托 `principal_names.shadow_fold_text`，角色词表 `company_space.roles`）。

真缺陷与修复：
1. 巨 int epoch 崩 `float()`、未来 epoch 钉死成员行永鲜、-0.0 非规范。现 exact 数值有界判定，未来（>now+300s）读 0，-0.0 归一。
2. evil dict/role 钩子崩 membership/squad/team 行读，影子键与判定键双身份。现 exact-str-key 行视图，影子字段键整行拒绝；存量影子行仍跳过不提升。
3. 全角 space/gate/owner id 是规范身份旁的第二身份（Space 面已 NFKC、成员面未折）。现成员面同折一身份；保留/secret 形/隐形/纯标点 space id 拒绝。
4. 影子角色/状态拼写（全角/零宽）读垃圾/idle，藏住真角色与 running。现词表影子判定读真值。
5. 纯标点 kind/name/owner 照存。现须字母/数字/符号实质，café/★ 合法名保留；updated 早于 created 现不早于创建呈现。
6. required_roles 无界迭代挂门、gate names 集合全物化。现有界扫描，超限拒绝不截断放行。

验证：守卫 `tests/test_member_check_f_20261227.py` 先红 5（+无界集合挂起）后绿 6；窄回归 member 五批 28 passed、space/squad/principal/owner/share 相关 32 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff/premerge 见 journal。
残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：未来 created/updated 读 0、global_legacy/role: 不再是成员 space id。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 g（2026-12-28）同形/保留身份残留

范围：成员残留同形/保留/evil 形状；member a-f 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/member_value.py`，保留/同形判定委托 `session_value`，不另立副本。

真缺陷与修复：
1. 西里尔同形或保留占位（null/none/undefined/n/a）space/principal 行读作规范成员，与真身份并存。现拒绝，café/中文保留。
2. 保留 owner/member/agent/model id 照进小队行。现身份标签保留/同形拒绝。
3. evil str 子类 space/principal/gate 值被提升为规范身份。现 exact str，钩子不跑。

验证：守卫 `tests/test_member_check_g_20261228.py` 先红 4 后绿 4；窄回归 member 六批 32 passed、space-b+session-j 10 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：同形/保留身份今后拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
