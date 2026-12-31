# 后端五家融合第五批分片 A：D 核销实盘登记（2026-12-19）

口径：满分成熟度、不要补丁重叠、双引擎、Space 后加。本表只登记、不双改：
taskiq / Casbin shadow / PC 聚合代码面在治理线与核心线在途，本片零代码改动，
只给合并后核销动作与验收命令。禁补丁双写 Mock、固定名/staging/releases/latest、
正式发布、enterprise/、云 terminal 均未触碰。

## 0. 基线与方法（实盘）

| 项 | 实测 |
|---|---|
| integration 基线 | `08433574e24675bf97d81931481a9348d2dc82bf`（本分支 `backend-five5/d-verify-20261219` 起点） |
| approval-peer | `corefusion3/approval-peer-20261219` = `5096a395`，`merge-base --is-ancestor 5096a395 08433574` = NO（未合并） |
| governance 合并线 | `governance/merge-20261219b` = `d28557f5`，同法 = NO（未合并） |
| corefusion3 合并线 | `682ebac8`，同法 = NO（未合并；含 approval-peer） |
| 主树 | `~/workspace/recovery/YHD-fwire-merge` 他线脏态 2095 项，未碰；本片隔离 sparse worktree（no-cone `/docs/*.md`，落盘 2.4M，docs 全树 36.3M 大图避配额） |
| 计数口径 A（代码/依赖面） | `git grep -I -n -i <词> <commit> -- src tests scripts config configs packaging compliance pyproject.toml oss-registry.yaml requirements.txt requirements-dev.txt uv.lock .env.example Dockerfile Makefile alembic migrations sidecar/src console-src/src`，文件数/命中行数 |
| 计数口径 B（生成物/文档面） | 单列：`docs/compliance/`、`docs/taskiq-retire-step1.md`，不混入口径 A |
| 合并重叠面 | governance 自 merge-base `e64fdb4b` 改 94 文件，与 integration 同期改动重叠仅 4 文件（`src/gateway/a2b.py`、`tests/test_ui2_roster_dual_render.py`、`ui2-clean/index.html`、`ui2-workbench/index.html`），与 taskiq/Casbin/PC 面无关；approval-peer 自 merge-base `351a257e` 改 8 文件，与 integration 重叠 0 文件 |
| 基线年龄警告 | governance 与 approval-peer 基线均早于 PC 聚合落地（两分支 `pc_pending` 均为 0，见 §5），分支计数不是合并后预测值；合并后必须按本表复数，PC 聚合不得回退 |

## 1. 总表

| # | 项 | integration `08433574` 现计数 | 未合分支计数 | 合并后核销动作 | 验收（见各节命令） |
|---|---|---|---|---|---|
| 1 | taskiq 引用/依赖/注册 | 28 文件 / 200 行（口径 A） | governance `d28557f5`：16 文件 / 27 行，功能面 0；approval-peer：28/200（未动此面） | 治理合并后复数；清 oss-registry `taskiq-dependencies` 登记、重生成清单/SBOM/NOTICES（§4）；注释/负测行明示保留 | §2 命令组，功能面归零 |
| 2 | Casbin shadow 层 | `casbin_shadow` 9 文件 / 72 行；shadow 本体 292 行；`JARVIS_CASBIN*` 7 文件 / 24 行 | governance：`casbin_shadow` 2 文件 / 3 行，功能面 0；新判定面 `casbin_decision.py` 138 行 | 治理合并后复数；更新 oss-registry pycasbin 条目旧述（§4）；pycasbin 引擎保留不删 | §3 命令组，shadow 功能面归零 |
| 3 | oss-registry 残留 | taskiq 主登记 + taskiq-dependencies 登记 + pycasbin shadow 旧述 | governance：taskiq 主登记已删，余 taskiq-dependencies 登记、pycasbin shadow 旧述、生成物未重生成 | 串行清登记 + 重生成四件生成物 + verify 门 | §4 命令组 |
| 4 | PC 聚合与通用单 Space 回填 | 聚合已落地（`pc_pending` 2 文件 / 8 行）；通用单 `space_id=NULL`，回填未做 | 两未合分支均无聚合（基线早）、未做回填 | approval-peer 合并后按 §6 清单串行回填；聚合判定不改 | §5/§6 命令与负测清单 |
| 5 | approval_requests 聚合泄漏面 | 6 面已核：聚合 fail-closed、无跨 Space 泄漏；通用单对非 root 不可见（功能缺口非泄漏） | 同上（分支无聚合面） | 回填后非 root 可见面自动扩至通用单，须跑跨 Space 负测 | §5 表 + §6 负测 |

## 2. ① taskiq 引用 / 依赖 / 注册面

### integration 现计数（28 文件 / 200 行，口径 A）

| 面 | 文件 / 行 | 明细 |
|---|---|---|
| src 功能面 | 13 文件 / 102 行 | `src/tasks/broker.py` 8、`handlers.py` 14、`registry.py` 12、`sqlite_broker.py` 8、`system_jobs.py` 23、`__init__.py` 4、`journal.py` 1、`local_handlers.py` 5、`local_scheduler.py` 4；`src/workers/runner.py` 3、`scheduler.py` 18、`__init__.py` 1；`src/workflow/audit_reconciliation.py` 1（注释） |
| 注册本体文件行数 | 4 文件 / 604 行 | `broker.py` 110 + `registry.py` 87 + `sqlite_broker.py` 257 + `handlers.py` 150 |
| 依赖/登记面 | 10 文件 / 53 行 | `pyproject.toml` 5（`taskiq>=0.11.0` + `taskiq-redis` extra）、`requirements.txt` 7（`taskiq==0.13.0`、`taskiq-dependencies==1.5.7` 及传递注释）、`uv.lock` 17、`config/supervisor.conf` 5、`packaging/stage_payload.py` 3、`scripts/release/freeze_checks.py` 2、`scripts/verify_oss_licenses.py` 1、`oss-registry.yaml` 9、`compliance/LICENSE-INVENTORY.{json,md}` 4 |
| 测试面 | 5 文件 / 45 行 | `tests/tasks/test_taskiq_queue.py` 13（本体 222 行）、`test_system_jobs_migration.py` 27、`test_heartbeat_converge.py` 1、`tests/workers/test_worker_entrypoints.py` 3、`tests/ai/test_bot_patrol_s3_4.py` 1 |
| 开关面 | `JARVIS_TASKIQ*` 9 文件 / 32 行；`JARVIS_TASK_BROKER` 10 文件 / 22 行 | `JARVIS_TASKIQ_LEGACY=1` 回退投递（`system_jobs.taskiq_legacy_enabled`）、`JARVIS_TASK_BROKER=sqlite/redis/memory`（`broker.py:49`） |
| 口径 B | `docs/taskiq-retire-step1.md` 66 行；`docs/compliance/THIRD-PARTY-NOTICES.txt` 2 行；`docs/compliance/sbom-cyclonedx.json` 8 行 | 退役说明 + 生成物 |

现状定性：退役第一步已落地（默认 LocalScheduler 单权威、taskiq 只剩 legacy 回退
投递与存量排空），第二步删除未入 integration。唯一调度权威已是 LocalScheduler，
taskiq 是保留的回退面，不是双写。

### 未合分支计数（governance `d28557f5`，16 文件 / 27 行）

| 面 | 文件 / 行 | 明细 |
|---|---|---|
| 功能面 | 0 | `broker/registry/sqlite_broker/handlers.py` 四文件已删；`pyproject/requirements/uv.lock/supervisor.conf/stage_payload/freeze_checks` taskiq 行清零；`docs/taskiq-retire-step1.md` 已删；`test_taskiq_queue.py` 已删 |
| src 注释面 | 7 文件 / 8 行 | `src/tasks/__init__/local_handlers/local_scheduler/system_jobs(2)/src/workers/__init__/runner/scheduler` 各 1-2 行「taskiq 已删」注释 |
| 测试注释/负测面 | 5 文件 / 11 行 | `test_system_jobs.py` 7（含旧 env 无作用负断言）、其余 4 文件各 1 行注释 |
| 登记/清单面 | 4 文件 / 8 行 | `oss-registry.yaml` 3（taskiq-dependencies 登记）、`compliance/LICENSE-INVENTORY.{json,md}` 4、`scripts/verify_oss_licenses.py` 1（注释例） |
| 口径 B | NOTICES 2 行、SBOM 8 行未重生成 | 与 integration 同数，属生成物残留（§4） |

approval-peer `5096a395` 此面与 integration 同数（28/200），未动。

### 合并后核销动作

1. 治理合并入 integration 后按口径 A 复数：功能面（src import/注册/依赖/开关）
   必须为 0；预期残留只剩注释/负测 19 行 + 登记/清单面（§4 清后归零）。
2. 注释/负测行保留并明示，不为凑零删负断言（旧 env 无作用、模块无 taskiq
   import 两条负测是退役守卫）。
3. `JARVIS_TASKIQ_LEGACY` / `JARVIS_TASK_BROKER` 生产代码面归零后，部署
   env 清单（如有）同步删两键；测试负断言保留。

### 验收命令（合并后在 integration 上跑）

```bash
git grep -I -n -i taskiq HEAD -- src pyproject.toml requirements.txt uv.lock config packaging scripts/release
# 期望：src 只剩「已删」注释行；依赖/登记文件 0 行
git ls-tree -r --name-only HEAD src/tasks tests/tasks | grep -E 'broker|registry|sqlite_broker|handlers|taskiq'
# 期望：只剩 local_handlers.py（LocalScheduler 面），无 broker/registry/sqlite_broker/handlers/test_taskiq_queue
python -m pytest tests/tasks/test_system_jobs.py tests/workers/test_worker_entrypoints.py tests/workers/test_process_supervisor.py -q
```

## 3. ② Casbin shadow 层

### integration 现计数

| 面 | 计数 |
|---|---|
| `casbin_shadow`（口径 A） | 9 文件 / 72 行：src 4 文件 / 10 行（`company_space/__init__.py` 4 再导出、`casbin_shadow.py` 4、`common/principal_names.py` 1 注释、`company_space/store.py` 1）、`pyproject.toml` 2（注释）、`oss-registry.yaml` 2、测试 3 文件 / 58 行 |
| shadow 本体 | `src/company_space/casbin_shadow.py` 292 行；`casbin_decision.py` 不存在 |
| 测试本体 | `test_casbin_shadow.py` 163 行、`test_casbin_enforce.py` 339 行、`test_p1_casbin_member_policy.py`（同在） |
| 开关面 | `JARVIS_CASBIN*` 7 文件 / 24 行：`JARVIS_CASBIN_ENFORCE=0` 回滚旧直判+影子双跑、`JARVIS_CASBIN_SHADOW=0` 只关对比记录 |
| 判定现状 | Casbin 正式判定 + legacy 直判双判对比，divergences/stats 生产消费者 0（仅再导出+测试）；浸泡证据 360 格 mismatch=0、4001 次对比 mismatch=0（治理分支判定面 docstring 引 JOURNAL-formal-casbin） |
| casbin 全词 | 16 文件 / 189 行（含 pycasbin 引擎依赖 `pycasbin==2.8.0`，保留面） |

### 未合分支计数（governance `d28557f5`）

| 面 | 计数 |
|---|---|
| `casbin_shadow` | 2 文件 / 3 行：`oss-registry.yaml` 2（pycasbin 条目旧述，§4）、`tests/company_space/test_casbin_decision.py` 1（负测 env） |
| 功能面 | 0：`casbin_shadow.py` 已删、env 回滚已删、`__init__` 再导出已改 |
| 新判定面 | `src/company_space/casbin_decision.py` 138 行：Casbin 与 membership 双判取交集、policy 由 `space_memberships` 派生不双写、缺包/异常 fail-closed 抛 `CasbinDecisionError`、无运行时开关 |
| 测试 | `test_casbin_decision.py` 261 行（由 `test_casbin_enforce.py` 改名演进，R066）；`test_casbin_shadow.py` 已删 |
| `JARVIS_CASBIN*` | 2 文件 / 3 行（oss 旧述 1 + 负测 2） |
| casbin 全词 | 14 文件 / 101 行（引擎保留） |

approval-peer 此面与 integration 同数，未动。

### 合并后核销动作

1. 复数 `casbin_shadow` 功能面归零（预期只剩 oss 旧述清后 0 + 负测 1 行）。
2. 判定权威唯一：`casbin_decision` + membership 交集；不得恢复 env 回滚开关
   （回滚靠代码版本）。
3. pycasbin 依赖与 policy 派生保留，不删引擎。

### 验收命令

```bash
git grep -I -n casbin_shadow HEAD -- src pyproject.toml
# 期望：0 行
git ls-tree -r --name-only HEAD src/company_space tests/company_space | grep casbin
# 期望：casbin_decision.py + test_casbin_decision.py + test_p1_casbin_member_policy.py，无 shadow/enforce
python -m pytest tests/company_space/test_casbin_decision.py tests/company_space/test_p1_casbin_member_policy.py -q
```

## 4. ③ oss-registry 残留

| 登记 | integration | governance `d28557f5` | 合并后动作 |
|---|---|---|---|
| `taskiq` 主登记 | `oss-registry.yaml:204` 起，`used: yes`，9 行命中内含主登记 6 行 | 已删 | 合并即清，复数确认 |
| `taskiq-dependencies` 登记 | `:1028` 起 7 行块，`used: no`，3 行命中 | 仍在（`:1009` 起） | 串行删整块（依赖已删，登记无对象） |
| `pycasbin` 登记 | `:398` 起，acknowledged 写影子双跑+`JARVIS_CASBIN_SHADOW`，action 写 `casbin_shadow.py` 惰性导入 | 同旧述未改（`:379` 起） | 改述为 `casbin_decision.py` 交集判定、无 env 开关；引擎/版本/许可不变 |
| `verify_oss_licenses.py:152` | taskiq-dependencies 注释例 1 行 | 同 | 换例或删例，不留已删包名 |
| `compliance/LICENSE-INVENTORY.{md,json}` | taskiq + taskiq-dependencies 各 1 条（4 行命中） | 未重生成，同数 | 重生成（`scripts/license_inventory.py`）后两条消失 |
| `docs/compliance/sbom-cyclonedx.json` | taskiq 两组件 8 行命中 | 未重生成，同数 | 重生成（`scripts/generate_sbom.py`）后两组件消失 |
| `docs/compliance/THIRD-PARTY-NOTICES.txt` | taskiq 两行（61/62 号） | 未重生成，同数 | 随 SBOM/清单重生成同步，序号重排 |
| oss-registry 全词引用 | `oss-registry` 23 文件 / 43 行（口径 A） | 23 文件 / 42 行 | 只核上列条目，不动其余登记 |

注意：生成物四件（LICENSE-INVENTORY md/json、SBOM、NOTICES）治理分支均未
重生成，合并本身不清残留，必须串行重生成并跑 verify 门；不得手改生成物凑数。

### 验收命令

```bash
git grep -I -n -i taskiq HEAD -- oss-registry.yaml compliance docs/compliance scripts/verify_oss_licenses.py
# 期望：0 行
git grep -I -n casbin_shadow HEAD -- oss-registry.yaml
# 期望：0 行
python scripts/license_inventory.py --check
python -m pytest tests/test_oss_registry_used_field.py -q
```

## 5. ④ PC 聚合件与通用单 Space 回填状态

### 聚合件现状（integration 已落地）

| 件 | 实测 |
|---|---|
| 聚合入口 | `src/gateway/approvals_center.py`（1032 行）`build_router(pc_factory=...)`，`src/gateway/main.py:3748-3756` 传 `permission_center_api.get_service` 既有单例，不新造账/API/Worker |
| 只读聚合 | `_pc_pending(viewer)`（`approvals_center.py:394-480`）：读 `list_approval_requests(status="pending")`，`origin="permission_center"`、`can_decide=False`、过期 pending 不聚合、读失败按空集 |
| 决定面 | 中心决定 PC 单 409（`pc_approval_not_decidable_here`）；唯一决定面仍 `/api/v2/approval-requests/{id}/approve|reject`，`_decide_guard` root-only（`permission_center_api.py:354-365`） |
| summary | `pc_pending` 计数与列表同源同判定（`approvals_center.py:753-764`） |
| 计数 | `pc_pending` 2 文件 / 8 行；`permission_center` 42 文件 / 125 行；`approval_requests` 20 文件 / 70 行 |
| 测试 | `tests/test_b06_pc_center_aggregation.py` 148 行（三批 D 落地，负测含非成员零泄漏、成员仅绑单可见、决定 409、过期不聚合） |
| 未合分支 | governance / approval-peer `pc_pending` 均 0 文件 / 0 行，`permission_center` 36/105、`approval_requests` 18/64——基线早于聚合，非删除；合并重叠面（§0）证明聚合文件不在两分支改动内，合并后须复数 `pc_pending` 仍为 2/8 量级 |

### 通用单 Space 回填状态（未做，串行待 approval-peer）

| 写入口 | 现状（integration） |
|---|---|
| `PermissionCenterService.create_approval_request`（`src/permission_center/service.py:850-873`） | `"space_id": (space_id or "") if resource else None`——resource 绑单写 space（可为空串），通用单恒 NULL，不解析 agent 绑定 |
| `evaluate(create_request=True)`（`service.py:839-844`） | 建单时不传 `resource`/`space_id`——evaluate 的 resource 参数在此路径丢失，建出的恒为通用单 NULL |
| gateway create（`permission_center_api.py:400-408`，模型 `ApprovalRequestCreate:139-148`） | 模型无 `resource`/`space_id` 字段，恒通用单 NULL |
| `runtime_gate` 建单（`src/permission_center/runtime_gate.py:604-612`） | 传 `args` 指纹、不传 resource/space，恒通用单 NULL |
| vault 绑单（`src/gateway/vault.py:749-757`） | 传 `resource+space_id`，绑单语义完整 |
| connect_apps 绑单（`src/integrations/connect_apps.py:906-917`） | 传 `resource+space_id=decision.space_id`，绑单语义完整 |
| 解析器 | `resolve_bot_space(bot_id)` 已存在（`src/company_space/store.py:736-750`）：无绑定/无公司库/jarvis 本体返回 None，异常返回 None；integration 引用 13 文件 / 29 行，PC service 内引用 0 |
| 存量行 | `approval_requests.space_id` 列已存在（`store.py:178` 建表 + `:268-272` 补列）；存量 NULL 行按 global_legacy 处置，不回写假归属 |

### approval_requests 聚合泄漏面（6 面已核）

| # | 面 | 判定 | 结论 |
|---|---|---|---|
| 1 | 中心聚合 `_pc_pending` 非 root | `space_id` 非空且 `approval_space_visible` membership 命中才可见；NULL 通用单直接跳过（`approvals_center.py:427-433`），owners 含默认账号不放行 | 无泄漏；代价是通用单对非 root 不可见（功能缺口） |
| 2 | 中心聚合 root / 内部调用 | root 全见（PC 唯一决定权威的处置视图）；`owners=None` 内部调用全见 | 设计内，非泄漏；内部调用不得直达未鉴权路由（现有挂载经 viewer dependency） |
| 3 | `GET /api/v2/approval-requests` 列表 | `own_bot_ids` + `space_id` 员工集合双过滤（`permission_center_api.py:383-397`）；root 无过滤全见 | 无跨账号泄漏 |
| 4 | 决定面 | `_decide_guard` root-only，带 space 上下文再校验 agent 在该 Space | 非 root 不可决，聚合 `can_decide=False` 与之一致 |
| 5 | `approval_space_visible` 空 space 返回 True | 函数本身对空 space 不收窄（`src/ai/approval.py:125-127`），靠调用方 gate | PC 聚合调用方已 gate NULL（面 1）；回填后通用单带 space，此面自动收紧；新调用方必须同样 gate，登记为回填负测项 |
| 6 | 消费/认领绑定 | resource 绑单消费须 resource+space 全等；通用消费只匹配 `resource IS NULL`、不看 space（`store.py:542-547`、claim 同 `:666-671`），且 agent_id 全等 | 回填给通用单写 space 不破消费/认领（通用分支不比 space）；跨 Space 偷单须同 agent，bot 单 Space 绑定下无此面 |

## 6. ⑤ approval-peer 合并后 PC 回填精确前置清单

前置事实：approval-peer 8 文件（`approvals.py`、`skill_draft_chain.py`、
`workbench.py`、`message_pages.py`、`workflow/store.py`、`openapi.yaml`、
peer-run 审计 doc、delete/invalidate 测试）与 PC 回填写面
（`permission_center/service.py`、`gateway/permission_center_api.py`、
`permission_center/runtime_gate.py`）零重叠，与 integration 重叠 0 文件。
串行等待是合并顺序纪律，不是代码依赖；合并后按下序执行，不另造账/判定。

### 前置（合并时）

- [ ] P1 approval-peer（或含其的 corefusion3 合并线）合入 integration，
      复数 `pc_pending` 聚合仍在（2 文件量级）、`test_b06_pc_center_aggregation.py` 绿。
- [ ] P2 合并后跑审批回归基线：`test_approval_delete_invalidate.py` +
      `test_permission_center.py` + `test_b06_pc_center_aggregation.py` +
      `test_b06_apr_space_isolation.py` 全绿，再动回填。

### 回填改动（单点收敛，不双写）

- [ ] B1 唯一回填点在 `create_approval_request`：通用单（无 resource）且
      调用方未给 space 时，`space_id = resolve_bot_space(agent_id)`；
      解析不到（无绑定/jarvis 本体/无公司库）保持 NULL，不假装归属。
      resource 绑单既有语义不变（调用方 space 优先，含空串语义不改）。
- [ ] B2 `evaluate(create_request=True)` 同口径：建单透传 `resource`
      （现丢失，§5 表）或明示保持通用单语义并登记理由——二选一写死，
      不得回填后仍静默丢 resource 绑定；透传时 space 由 B1 解析。
- [ ] B3 gateway create 与 runtime_gate 不新增 space 字段/参数，靠 B1
      单点解析自动覆盖；前端不作权威，不传 space。
- [ ] B4 审计 `approval_request_created` 补记 `space_id`（现审计字段无
      space，`service.py` 建单审计段），便于回填后核销追踪。
- [ ] B5 存量 NULL 行不删、不回写：root 可见处置，非 root 继续不可见；
      新单回填后非 root 聚合自动扩至通用单，中心判定代码不改。
- [ ] B6 消费/认领不改（§5 面 6 已证通用分支不比 space）；vault /
      connect_apps 绑单路径不改。

### 负测（回填同批落地，先红后绿）

- [ ] N1 通用单回填：已绑 Space 的 bot 建通用单，行 `space_id` = 绑定
      Space；同 Space 成员中心聚合可见、can_decide=False；跨 Space
      非成员零可见（列表 + summary 计数同口径）。
- [ ] N2 未绑 bot / jarvis 本体建通用单，`space_id` 仍 NULL，非 root
      不可见、root 可见。
- [ ] N3 存量 NULL 行（回填前建）回填后仍 NULL、非 root 不可见。
- [ ] N4 决定仍 root 门：非 root 经中心 409、经 PC 决定面被拒；root
      决定后通用单消费/认领仍成功（space 回填不破通用消费）。
- [ ] N5 evaluate 路径：`create_request=True` 建单 space 与 B2 裁定一致
      （透传 resource 时绑单全等消费成立；保持通用时登记断言）。
- [ ] N6 owners 含默认账号的非 root 对他 Space 通用单零泄漏（沿三批 D
      聚合负测口径扩至通用单）。

### 验收命令（回填批）

```bash
python -m pytest tests/test_b06_pc_center_aggregation.py tests/test_permission_center.py tests/test_b06_apr_space_isolation.py tests/gateway/test_approval_delete_invalidate.py -q
git grep -I -n resolve_bot_space HEAD -- src/permission_center
# 期望：service.py 唯一回填点 1 处引用，不多点解析
```

## 7. 本片交付与保留

- 本片只新增本登记表 1 文件，零代码/依赖/登记改动；taskiq、Casbin、PC
  三面计数与核销动作如上，合并后由串行合并批按表复数执行。
- 保留串行项：治理合并后 taskiq/Casbin 复数 + oss 登记清 + 生成物重生成；
  approval-peer 合并后 PC 通用单回填（§6 清单）；Space 后加最终负测
  （第五批分片 D）覆盖回填后跨 Space 面。

## 7. 第六批分片 A 复核（2026-12-19，backend-five6/verify-20261219 @723eae85）

口径不变：满分成熟度、不要补丁重叠、双引擎、Space 后加；未合只登记不双改。

### 7.1 祖先核（实盘）

| 项 | 实测 |
|---|---|
| 本分支基线 | `723eae85`（backend-five5 语义合并入 integration） |
| 现 integration | `f432f7c1`（723 之上 +2：`9f9f0f7b` OTel 唯一权威、`f432f7c1` Pydantic AI 转正；全局线） |
| approval-peer `5096a395` | 对 723 与 f432 均非祖先（NO/NO），未合 |
| corefusion3/merge `682ebac8` | 对 723 与 f432 均非祖先（NO/NO），未合 |
| governance/merge-20261219b `d28557f5` | 对 723 与 f432 均非祖先（NO/NO），未合 |
| merge-base | governance/corefusion3 与 f432 均为 `e64fdb4b`；approval-peer 为 `351a257e`（与 §0 一致，基线年龄警告继续有效） |

结论：三线仍未合，PC 回填 / taskiq 删除 / Casbin shadow 退役继续只登记、
不双改；本片零代码改动。

### 7.2 现 integration 计数（口径 A，与 §0 同口径 git grep 对象库）

| 词 | 723eae85 | f432f7c1（现 integration） | governance d28557f5 | approval-peer 5096a395 |
|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 16 / 27（功能面 0） | 28 / 200 |
| casbin（全词） | 16 / 189 | 16 / 189 | — | — |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3（功能面 0） | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 7 / 24 |
| pc_pending | 3 / 9 | 3 / 9 | 0 / 0（基线早于聚合） | 0 / 0（同左） |

与 §1 对照：taskiq 28/200、casbin_shadow 9/72、JARVIS_CASBIN 7/24 自
08433574 至 f432 未变（五批合并未动此面）；pc_pending 2/8→3/9（聚合面
新增 1 处引用，非回退）。723→f432 两提交未动 taskiq/Casbin/PC 面。

### 7.3 oss-registry / SBOM 重生成条件核（本片不重生成，登记条件）

现有脚本（723 实盘）：

- `scripts/generate_sbom.py`：`--verify-only` 本片实跑 exit 0——SBOM
  `docs/compliance/sbom-cyclonedx.json` 251 组件 = requirements pinned 200
  + native 7 + ported upstream 36 + dual-engine 8，名称/版本精确匹配、
  无重复；uv.lock 277 包、77 包仅在 lock（既存漂移，脚本明示不修，
  lock resync 为单独裁定）。`--check`（字节级重生成比对）需
  `cyclonedx_py` 模块，本机系统 python 与两 venv 均无此模块，exit 1
  为环境缺件、非内容漂移——本片不在无工具链时手改生成物冒充重生成。
- `scripts/build_five_upstream_compliance.py --check` exit 0
  （FIVE-UPSTREAM-COMPLIANCE.md 与五家源包同步）。
- `scripts/verify_oss_licenses.py`：需 dist payload 或 --env 分发集，
  本 sparse worktree 无 payload，未跑（发布门禁面，不冒充已验）。

现状登记：oss-registry.yaml（723）仍含 taskiq 主登记（:204）、
pycasbin shadow 旧述（:398，JARVIS_CASBIN_SHADOW）、taskiq-dependencies
登记（:1028）；723→f432 仅改 opentelemetry/pydantic-ai action 文案与
pyproject 注释、无依赖 pin 变化，SBOM 不因此过期，无需为 f432 重生成。

重生成触发条件（满足才做，单点串行）：① governance 合并入 integration
（requirements/pyproject taskiq 与 casbin 面变化落地）；② 在合并树上
cyclonedx_py 可用（CI Windows job 同款工具链）；③ 顺序：清 oss-registry
残留登记（taskiq-dependencies、pycasbin 旧述）→ `generate_sbom.py`
生成 → `--verify-only` + `--check` 双过 → build_five `--check` →
LICENSE-INVENTORY/NOTICES 同步重生成 → 按 §7.2 口径复数 taskiq/
casbin_shadow 功能面归零。合并前在本分支重生成只会与治理面双改冲突，
故只登记。

### 7.4 合并后串行步骤（阻塞解除序）

1. governance/merge 线合入 integration（主线串行合并，本片不代合）→
   按 §7.2 口径复数，taskiq/casbin_shadow 功能面应归零（注释/负测保留
   明示）；不归零即查合并冲突面，不另起删除分支双改。
2. 同一合并树单点清 oss-registry 残留 + 按 §7.3 条件重生成四件生成物
   并 verify 双过，计数前后入登记表。
3. approval-peer/corefusion3 合入后，按 §6 清单 P1-P2+B1-B6+N1-N6 串行
   做 PC 通用单 Space 回填；聚合判定不改；回填后跑跨 Space 负测
   （§5/§6），pc_pending 复数不得回退为 0。
4. Space 后加最终负测在 1–3 后全量跑（分片 D 面），不提前以 Space
   适配裁剪上游核心。

阻塞项（本片）：三线未合（7.1）+ cyclonedx_py 工具链缺件（7.3）；
两者均非本片可单方解除，已登记待主线串行合并。

## 8. 第八批分片 C 复核（2026-12-19，backend-five8/verify-20261219 @64c6715d）

口径不变：满分成熟度、不要补丁重叠、双引擎、Space 后加；未合只登记
不双改。本片零代码改动，只更新本登记表。

### 8.1 祖先核（实盘，merge-base --is-ancestor 对 integration 64c6715d）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `64c6715d`（七批语义合并 CAS 快进后） |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先 NO，未合；merge-base `351a257e`，ahead 1 / behind 150 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先 NO，未合；merge-base `e64fdb4b`，ahead 9 / behind 137 |
| governance/merge-20261219b `d28557f5` | 非祖先 NO，未合；merge-base `e64fdb4b`，ahead 17 / behind 137 |
| governance/merge-20261219c `125673ba`（在途已推进） | 非祖先 NO，未合；merge-base `e060a274`，ahead 43 / behind 51；顶三提交：`125673ba` orphan Hermes detection 承认、`7fa91421` ui2 legacyClaimHTML、`5995c2f6` 治理语义合并（412daa71 x integration e060a274） |

结论：四线均未合，PC 剩余项 / taskiq 删除 / Casbin shadow 退役 /
oss 登记清继续只登记、不双改；串行核销待主线合并后按 §7.4 序执行。
gov-c 基线已推进至 e060a274（§0 基线年龄警告对 gov-c 部分解除，
见 8.2 pc_pending），gov-b 与 approval-peer 警告继续有效。

### 8.2 现 integration 计数（口径 A，与 §0/§7.2 同口径 git grep 对象库）

| 词 | integration 64c6715d | §7.2（723/f432） | governance-c 125673ba | governance-b d28557f5（§7.2） |
|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27（功能面 0） |
| casbin（全词） | 16 / 189 | 16 / 189 | 15 / 103 | — |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3（功能面 0） |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 | 0 / 0（基线早于聚合） |

integration 五词计数与六批复核完全一致：五至七批合并未动
taskiq/Casbin/PC 聚合面，无回退。gov-c 相对 gov-b：taskiq 16/27→
15/25、casbin_shadow 与 JARVIS_CASBIN 同为 2/3（功能面 0 口径不变），
且已含 PC 聚合（pc_pending 3/9 与 integration 同数）——gov-c 合并时
聚合面不再是基线差风险，合并后仍须按口径 A 复数确认不回退。

### 8.3 PC 回填状态更新（§5/§6 清单核销进度）

- B1 已落地（backend-five6 分片 D，非待 approval-peer）：
  `src/permission_center/service.py:866-887` 唯一回填点——调用方
  space_id 为 None 时 `resolve_bot_space(agent_id)` 解析，显式 ""
  （global_legacy 意图）不改写，无绑定保持旧标记（resource 绑单 ""、
  通用单 None），不伪造归属；resource 绑单显式 space 不受影响。
- B4 已落地：审计 `approval_request_created` 已补记 `space_id`
  （service.py 建单审计段，row.get("space_id")）。
- B3/B5/B6 口径不变：gateway create / runtime_gate 不新增 space 字段，
  靠 B1 单点覆盖；存量 NULL 行不删不回写；消费/认领通用分支不比
  space，vault/connect_apps 绑单路径未改。
- B2 仍未做（唯一 PC 代码剩余项）：`evaluate(create_request=True)`
  建单仍不透传 resource（service.py:840-847），建出通用单靠 B1
  回填 space；「透传 resource」或「明示保持通用单语义」二选一仍待
  裁定写死，不得静默丢绑定。此面与 approval-peer 写面零重叠
  （§6 前置事实），但按合并顺序纪律串行：approval-peer/corefusion3
  合入后与 P1/P2 回归、N1-N6 负测同批核销，本片不双改。
- P1/P2/N1-N6 仍待 approval-peer 合入后执行；pc_pending 3/9 为
  合并后复数基线（不得回退为 0 或聚合丢失）。

### 8.4 oss-registry / SBOM 现状（本片不重生成，登记条件不变）

- integration oss-registry.yaml 残留同 §7.3：taskiq 主登记 :204、
  pycasbin shadow 旧述 :398、taskiq-dependencies 登记 :1028。
- gov-c oss-registry.yaml 已无 taskiq / taskiq-dependencies 登记
  （grep 零命中），仅余 pycasbin :368——治理合并后 oss 清单只剩
  pycasbin 旧述更新 + 生成物重生成，串行单点做（§7.3 条件①②③
  不变：治理合入 + cyclonedx_py 可用 + 合并树单点生成 verify 双过）。
- SBOM docs/compliance/sbom-cyclonedx.json 现 253 组件（§7.3 时
  251，五至七批 ported/dual-engine 增补所致）；本片 sparse 仅
  docs/*.md，未跑 generate_sbom --verify-only，不冒充已验；
  重生成仍待治理合并后单点串行，合并前重生成即与治理面双改。

### 8.5 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c（或含其的治理线）→ 口径 A 复数
   taskiq/casbin_shadow 功能面归零（预期残留注释/负测，gov-c
   15/25 与 2/3 为合并前参照）→ 同树清 pycasbin 旧述 + 重生成
   SBOM/NOTICES/清单 verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归基线 →
   B2 二选一裁定落地 + N1-N6 负测同批 → pc_pending 复数 3/9
   量级不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 D 面）。

阻塞项：四线未合（8.1）+ cyclonedx_py 工具链缺件（§7.3）；
均非本片可单方解除。未动主树/固定名/staging/releases/latest，
未正式发布，enterprise/ee/云未触。

## 9. 第九批分片 C 复核（2026-12-19，backend-five9/verify-20261219 @ccc01700）

口径不变：全部批准、不要补丁重叠、双引擎、Space 后加；未合只登记
不双改。本片零代码改动，只更新本登记表。主树脏态未碰，隔离
worktree `YHD-backend-five9-verify`。

### 9.1 祖先核（merge-base --is-ancestor 对 integration ccc01700）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `ccc01700`（八批语义合并后，与派单基线一致） |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 193 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 180 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 180 |
| governance/merge-20261219c `487cd1d7`（tip 已由 `125673ba` 推进） | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 94；新顶 `487cd1d7` fix(policy): classify memory.claim_global_legacy HIGH |

结论：四线仍均未合。PC B2 / taskiq 删除 / Casbin shadow 退役 /
oss 登记清继续只登记、不双改；串行核销待主线合并后按 §7.4/§8.5 序。

### 9.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration ccc01700 | §8.2（64c6715d） | governance-c 487cd1d7 |
|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 |
| casbin（全词） | 16 / 189 | 16 / 189 | 15 / 103 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 |

五词与八批复核逐数一致：八批合并未动 taskiq/Casbin/PC 聚合面，
无回退。gov-c 新顶 487cd1d7 五词计数与 125673ba 时完全一致
（policy 分类提交未动此五面），功能面 0 口径不变。

### 9.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项：`src/permission_center/service.py:839-847`
  `evaluate(create_request=True)` 建单仍不透传 resource，靠 B1
  单点回填 space；二选一裁定（透传 resource / 明示通用单语义）
  仍待 approval-peer/corefusion3 合入后与 P1/P2、N1-N6 同批核销。
- integration oss-registry.yaml 残留不变：taskiq 主登记 :204、
  pycasbin shadow 旧述 :399、taskiq-dependencies 登记 :1029。
  gov-c oss-registry.yaml 仍无 taskiq/taskiq-dependencies 登记，
  仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 248 组件
  （64c6715d 时 253，八批合并后 -5；gov-c 227）。本片未跑
  generate_sbom --verify-only，不冒充已验；重生成仍待治理合并后
  单点串行（§7.3 条件不变），合并前重生成即与治理面双改。

### 9.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/casbin_shadow
   功能面归零（参照 gov-c 15/25、2/3）→ 同树清 pycasbin 旧述 +
   重生成 SBOM/NOTICES/清单 verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 → B2 裁定
   落地 + N1-N6 负测 → pc_pending 复数不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 D 面）。

阻塞项：四线未合（9.1）+ cyclonedx_py 工具链缺件（§7.3）；
均非本片可单方解除。未动主树/固定名/staging/releases/latest，
未正式发布，enterprise/ee/云未触。

## 10. 第十批分片 C 复核（2026-12-19，backend-five10/verify-20261219 @8b2ba253）

口径不变：Hughes 全部批准、明确批准已核验仓库隔离 worktree 运行
Git/构建/测试；唯一总纲、不要补丁重叠、双引擎、Space 后加。
未合只登记不双改。本片零代码改动，只更新本登记表。主树脏态未碰，
隔离 sparse worktree `YHD-backend-five10-verify`（no-cone `/docs/*.md`），
基线 integration `8b2ba253` 与派单一致。

### 10.1 祖先核（merge-base --is-ancestor 对 integration 8b2ba253）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `8b2ba25306bc48f54e77c0957ed57cf091fb2a25` |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 220；tip 未推进 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 207；tip 未推进 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 207；tip 未推进 |
| governance/merge-20261219c `487cd1d7` | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 121；tip 与九批一致，未再推进 |

结论：四线仍均未合（tip 全部与九批 §9.1 逐一相同，仅 behind
随 integration 前进而增）。PC B2 / taskiq 删除 / Casbin shadow
退役 / oss 登记清继续只登记、不双改；串行核销待主线合并后按
§7.4/§8.5/§9.4 序。本片无已合项，故无串行删旧动作可执行。

### 10.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration 8b2ba253 | §9.2（ccc01700） | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer 5096a395 / corefusion3 682ebac8 |
|---|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 16 / 188 | 16 / 189 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 | 0 / 0 | 0 / 0 |

唯一变化：casbin 全词 189→188 行。根因实查（diff ccc01700..8b2ba253）：
oss-registry.yaml 中 simpleeval 条目 action 旧文误含「pycasbin 传递
依赖」一句，全球扩展第七批改写为 simpleeval 唯一权威述后该行不再
命中 casbin；非 shadow 面变化（casbin_shadow 9/72、JARVIS_CASBIN
7/24 逐数不变）。taskiq 28/200、pc_pending 3/9 逐数不变：九批
合并未动 taskiq/Casbin shadow/PC 聚合面，无回退。gov-c 五词计数
与九批完全一致；gov-b 与 approval-peer/corefusion3 计数与 §0/§2/§3
基线期一致（pc_pending 0 系其基线早于 PC 聚合落地，合并后须复数
防回退，§0 基线年龄警告不变）。

### 10.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项：`src/permission_center/service.py:839-846`
  `evaluate(create_request=True)` 建单仍只透传 agent_id/category/
  action/operation_type/session_id/title/detail/actor，不透传
  resource/space_id，靠 create_approval_request 内 B1 单点按
  resolve_bot_space 回填 space；二选一裁定（透传 resource /
  明示通用单语义）仍待 approval-peer/corefusion3 合入后与
  P1/P2、N1-N6 同批核销。九批未动此面（行号与 §9.3 一致）。
- integration oss-registry.yaml 残留：taskiq 主登记 :204、
  pycasbin :399、taskiq-dependencies 登记 :1039（§9.3 时 :1029，
  其间他批登记增行致行号后移，条目本身未清）。gov-c
  oss-registry.yaml 仍无 taskiq/taskiq-dependencies 登记，
  仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 249 组件
  （ccc01700 时 248，九批合并后 +1；gov-c 227）。本片 sparse
  仅 docs/*.md，未跑 generate_sbom --verify-only，不冒充已验；
  重生成仍待治理合并后单点串行（§7.3 条件不变），合并前
  重生成即与治理面双改。

### 10.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/casbin_shadow
   功能面归零（参照 gov-c 15/25、2/3）→ 同树清 pycasbin 旧述 +
   重生成 SBOM/NOTICES/清单 verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 → B2 裁定
   落地 + N1-N6 负测 → pc_pending 复数 3/9 量级不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 B 面）。

阻塞项：四线未合（10.1）+ cyclonedx_py 工具链缺件（§7.3）；
均非本片可单方解除。未动主树/固定名/staging/releases/latest，
未正式发布，enterprise/ee/云未触。

## 11. 第十一批分片 C 复核（2026-12-19，backend-five11/verify-20261219 @4e471b96）

口径不变：Hughes 全部批准；唯一总纲、不要补丁重叠、双引擎、
Space 后加。未合只登记不双改，已合才串行核销。本片零代码改动，
只更新本登记表。隔离 sparse worktree `YHD-backend-five11-verify`
（no-cone `/docs/*.md`），基线 integration `4e471b96` 与派单一致，
主树未碰。

### 11.1 祖先核（merge-base --is-ancestor 对 integration 4e471b96）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `4e471b96de3efdf8c5e55f10f3f35005c61490f3` |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 248；tip 未推进 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 235；tip 未推进 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 235；tip 未推进 |
| governance/merge-20261219c `487cd1d7` | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 149；tip 与十批一致，未再推进 |

结论：四线仍均未合（tip 全部与十批 §10.1 逐一相同，仅 behind
随 integration 前进而增）。PC B2 / taskiq 删除 / Casbin shadow
退役 / oss 登记清继续只登记、不双改；串行核销待主线合并后按
§7.4/§8.5/§9.4/§10.4 序。本片无已合项，故无串行删旧动作可执行。

### 11.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration 4e471b96 | §10.2（8b2ba253） | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer 5096a395 / corefusion3 682ebac8 |
|---|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 16 / 188 | 16 / 188 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 | 0 / 0 | 0 / 0 |

五词计数与十批逐数相同，零变化、零回退：十批合并（jarvis/space/
verify/deadcode + fe12）未动 taskiq/Casbin shadow/PC 聚合面。
gov-c 五词计数与九、十批完全一致；gov-b 与 approval-peer/
corefusion3 计数与 §0/§2/§3 基线期一致（pc_pending 0 系其基线
早于 PC 聚合落地，合并后须复数防回退，§0 基线年龄警告不变）。

### 11.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项（§10.3 登记面未变，pc_pending 3/9
  逐数不变佐证）：通用单建单不透传 resource/space_id、靠 B1
  单点按 resolve_bot_space 回填 space；二选一裁定（透传
  resource / 明示通用单语义）仍待 approval-peer/corefusion3
  合入后与 P1/P2、N1-N6 同批核销。本片 sparse 仅 docs/*.md，
  未重读 service.py 行号，不冒充已复核行级现状。
- integration oss-registry.yaml 残留：taskiq 主登记 :207、
  pycasbin :404、taskiq-dependencies 登记 :1044（§10.3 时
  :204/:399/:1039，其间他批登记增行致行号后移，条目本身未清）。
  gov-c oss-registry.yaml 仍无 taskiq/taskiq-dependencies 登记，
  仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 250 组件
  （8b2ba253 时 249，十批合并后 +1；gov-c 227）。本片未跑
  generate_sbom --verify-only，不冒充已验；重生成仍待治理
  合并后单点串行（§7.3 条件不变），合并前重生成即与治理面双改。

### 11.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/casbin_shadow
   功能面归零（参照 gov-c 15/25、2/3）→ 同树清 pycasbin 旧述 +
   重生成 SBOM/NOTICES/清单 verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 → B2 裁定
   落地 + N1-N6 负测 → pc_pending 复数 3/9 量级不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 B 面）。

阻塞项：四线未合（11.1）+ cyclonedx_py 工具链缺件（§7.3）；
均非本片可单方解除。未动主树/固定名/staging/releases/latest，
未正式发布，enterprise/ee/云未触。

## 12. 第十二批分片 C 复核（2026-12-19，backend-five12/verify-20261219 @45e2aa84）

口径不变：Hughes 全部批准、自己解决；唯一总纲、不要补丁重叠、
双引擎、Space 后加。未合只登记不双改，已合才串行核销。本片
零代码改动，只更新本登记表。隔离 worktree
`YHD-backend-five12-verify`，基线 integration `45e2aa84`
（`integration/jarvis-2.0` 实查同值）与派单一致，主树未碰。

### 12.1 祖先核（merge-base --is-ancestor 对 integration 45e2aa84）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `45e2aa8400f2b7a46229ecc247ab50ed044eee56` |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 267；tip 未推进 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 254；tip 未推进 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 254；tip 未推进 |
| governance/merge-20261219c `487cd1d7` | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 168；tip 与十一批一致，未再推进 |

结论：四线仍均未合（tip 全部与十一批 §11.1 逐一相同，仅
behind 随 integration 前进而增）。PC B2 / taskiq 删除 /
Casbin shadow 退役 / oss 登记清继续只登记、不双改；串行
核销待主线合并后按 §11.4 序。本片无已合项，故无串行删旧
动作可执行。

### 12.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration 45e2aa84 | §11.2（4e471b96） | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer 5096a395 / corefusion3 682ebac8 |
|---|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 17 / 189 | 16 / 188 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 | 0 / 0 | 0 / 0 |

四词逐数不变；casbin 全词 +1 文件 / +1 行已定位根因：
十一批 D deadcode 在 `pyproject.toml` 新增注释行提及
「此前仅 pycasbin 传递依赖、src 零 import」（path_glob
唯一判定原语登记），pyproject 此前不在 casbin 命中集。
属登记注释增行，非 shadow 面回退——casbin_shadow 9/72、
JARVIS_CASBIN 7/24 逐数不变佐证。gov-c / gov-b /
approval-peer / corefusion3 五词计数与十一批完全一致
（pc_pending 0 系基线早于 PC 聚合，§0 警告不变）。

### 12.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项（§11.3 登记面未变，pc_pending
  3/9 逐数不变佐证）：二选一裁定仍待 approval-peer/
  corefusion3 合入后与 P1/P2、N1-N6 同批核销。
- integration oss-registry.yaml 残留行号与十一批逐一相同：
  taskiq 主登记 :207、pycasbin :404、taskiq-dependencies
  登记 :1044，条目本身未清。gov-c 仍无 taskiq/
  taskiq-dependencies 登记，仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 250 组件
  （与十一批同数；gov-c 227）。本片实跑
  `python3 scripts/generate_sbom.py --verify-only` rc=0：
  250 组件与 requirements.txt 钉 194 + native 7 + 五家
  移植 35 + 双引擎 14 精确匹配（名+版本、无重复）；
  uv.lock 271 包、77 包仅在 lock 的漂移警告为既有
  （脚本明示非本脚本修复项，锁重同步另行裁定）。
  注：十一批 D JOURNAL 记「根 SBOM 250→249」，本树
  docs SBOM 实测仍 250 且 verify 精确匹配，以实盘为准
  登记，不冒充已降。重生成仍待治理合并后单点串行
  （§7.3 条件不变），合并前重生成即与治理面双改。

### 12.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/
   casbin_shadow 功能面归零（参照 gov-c 15/25、2/3）→
   同树清 pycasbin 旧述 + 重生成 SBOM/NOTICES/清单
   verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 →
   B2 裁定落地 + N1-N6 负测 → pc_pending 复数 3/9 量级
   不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 B 面）。

阻塞项：四线未合（12.1）；cyclonedx_py 缺件本片未复核
（verify-only 不依赖该件且已实跑通过，不冒充全链可用）。
未动主树/固定名/staging/releases/latest，未正式发布，
enterprise/ee/云未触。

## 13. 第十三批分片 C 复核（2026-12-19，backend-five13/verify-20261219 @0d65304c）

口径不变：Hughes 全部批准、自己解决；唯一总纲、不要补丁重叠、
双引擎、Space 后加。未合只登记不双改，已合才串行核销。本片
零代码改动，只更新本登记表。隔离 sparse worktree
`YHD-backend-five13-verify`，基线 integration `0d65304c`
（`integration/jarvis-2.0` 实查同值）与派单一致，主树未碰。

### 13.1 祖先核（merge-base --is-ancestor 对 integration 0d65304c）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `0d65304cfe768fde398cd81aa94caa30ddc6a6b0` |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 286；tip 未推进 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 273；tip 未推进 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 273；tip 未推进 |
| governance/merge-20261219c `487cd1d7` | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 187；tip 与十二批一致，未再推进 |

结论：四线仍均未合（tip 全部与十二批 §12.1 逐一相同，仅
behind 随 integration 前进而增）。PC B2 / taskiq 删除 /
Casbin shadow 退役 / oss 登记清继续只登记、不双改；串行
核销待主线合并后按 §12.4 序。本片无已合项，故无串行删旧
动作可执行。

### 13.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration 0d65304c | §12.2（45e2aa84） | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer 5096a395 / corefusion3 682ebac8 |
|---|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 17 / 189 | 17 / 189 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 3 / 9 | 3 / 9 | 3 / 9 | 0 / 0 | 0 / 0 |

五词与十二批逐数不变（casbin 全词 17/189 含十一批 D 的
pyproject 注释行，§12.2 根因不变）；gov-c / gov-b /
approval-peer / corefusion3 五词计数亦与十二批完全一致
（pc_pending 0 系基线早于 PC 聚合，§0 警告不变）。

### 13.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项（§12.3 登记面未变，pc_pending
  3/9 逐数不变佐证）：二选一裁定仍待 approval-peer/
  corefusion3 合入后与 P1/P2、N1-N6 同批核销。
- integration oss-registry.yaml 残留行号与十二批逐一相同：
  taskiq 主登记 :207、pycasbin :404、taskiq-dependencies
  登记 :1044，条目本身未清。gov-c 仍无 taskiq/
  taskiq-dependencies 登记，仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 252 组件
  （十二批 250，+2；gov-c 227）。本片实跑
  `python3 scripts/generate_sbom.py --verify-only` rc=0：
  252 组件与 requirements.txt 钉 194 + native 7 + 五家
  移植 36 + 双引擎 15 精确匹配（名+版本、无重复）；
  增量在移植 35→36、双引擎 14→15（十二批合并与
  global14 带入，verify 精确匹配佐证非漂移）；
  uv.lock 271 包、77 包仅在 lock 的漂移警告为既有
  （脚本明示非本脚本修复项，锁重同步另行裁定）。
  重生成仍待治理合并后单点串行（§7.3 条件不变），
  合并前重生成即与治理面双改。

### 13.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/
   casbin_shadow 功能面归零（参照 gov-c 15/25、2/3）→
   同树清 pycasbin 旧述 + 重生成 SBOM/NOTICES/清单
   verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 →
   B2 裁定落地 + N1-N6 负测 → pc_pending 复数 3/9 量级
   不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 B 面）。

阻塞项：四线未合（13.1）；cyclonedx_py 缺件本片未复核
（verify-only 不依赖该件且已实跑通过，不冒充全链可用）。
未动主树/固定名/staging/releases/latest，未正式发布，
enterprise/ee/云未触。

## 14. 第十四批分片 D 复核（2026-12-19，backend-five14/verify-20261219 @60c31896）

口径不变：Hughes 全部批准、自己解决；唯一总纲、不要补丁重叠、
双引擎、Space 后加。未合只登记不双改，已合才串行核销。本片
零代码改动，只更新本登记表。隔离 sparse worktree
`YHD-backend-five14-verify`，基线 integration `60c31896`
（`integration/jarvis-2.0` 实查同值）与派单一致，主树未碰。

### 14.1 祖先核（merge-base --is-ancestor 对 integration 60c31896）

| 项 | 实测 |
|---|---|
| 本分支基线 / 现 integration | `60c31896511d85d486890d843793d7f247e464a8` |
| corefusion3/approval-peer-20261219 `5096a395` | 非祖先，未合；merge-base `351a257e`，ahead 1 / behind 374；tip 未推进 |
| corefusion3/merge-20261219 `682ebac8` | 非祖先，未合；merge-base `e64fdb4b`，ahead 9 / behind 361；tip 未推进 |
| governance/merge-20261219b `d28557f5` | 非祖先，未合；merge-base `e64fdb4b`，ahead 17 / behind 361；tip 未推进 |
| governance/merge-20261219c `487cd1d7` | 非祖先，未合；merge-base `e060a274`，ahead 44 / behind 275；tip 与十三批一致，未再推进 |

结论：四线仍均未合（tip 全部与十三批 §13.1 逐一相同，仅
behind 随 integration 前进而增）。PC B2 / taskiq 删除 /
Casbin shadow 退役 / oss 登记清继续只登记、不双改；串行
核销待主线合并后按 §13.4 序。本片无已合项，故无串行删旧
动作可执行。

### 14.2 现 integration 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | integration 60c31896 | §13.2（0d65304c） | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer 5096a395 / corefusion3 682ebac8 |
|---|---|---|---|---|---|
| taskiq | 28 文件 / 200 行 | 28 / 200 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 17 / 189 | 17 / 189 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 4 / 11 | 3 / 9 | 3 / 9 | 0 / 0 | 0 / 0 |

四词逐数不变；pc_pending +1 文件 / +2 行已定位根因：
十三批 A space `6d2222b8` 新增
`tests/test_backend_five13_space_negtests.py:178,186` 两条
summary `pc_pending` 负测断言（祖先绕成员门计数不泄漏），
属负测增行，非 PC 聚合回退——`approvals_center.py` 五处
命中与十三批逐一相同佐证。gov-c / gov-b / approval-peer /
corefusion3 五词计数与十三批完全一致（pc_pending 0 系
基线早于 PC 聚合，§0 警告不变）。

### 14.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项（§13.3 登记面未变）：二选一
  裁定仍待 approval-peer/corefusion3 合入后与 P1/P2、
  N1-N6 同批核销；pc_pending 复数基准更新为 4/11。
- integration oss-registry.yaml 残留：taskiq 主登记
  :207、pycasbin :404 与十三批相同；taskiq-dependencies
  登记 :1044→:1060（十三批合并后 oss-registry 增行
  移位，条目本身未清）。gov-c 仍无 taskiq/
  taskiq-dependencies 登记，仅余 pycasbin :368。
- SBOM docs/compliance/sbom-cyclonedx.json 现 263 组件
  （十三批 252，+11；gov-c 227）。本片实跑
  `python3 scripts/generate_sbom.py --verify-only` rc=0：
  263 组件与 requirements.txt 钉 195 + native 7 + 五家
  移植 41 + 双引擎 20 精确匹配（名+版本、无重复）；
  uv.lock 271 包、76 包仅在 lock 的漂移警告为既有
  （脚本明示非本脚本修复项，锁重同步另行裁定）。
  重生成仍待治理合并后单点串行（§7.3 条件不变），
  合并前重生成即与治理面双改。

### 14.4 阻塞与下一步（串行序不变）

1. 主线串行合 governance-c → 口径 A 复数 taskiq/
   casbin_shadow 功能面归零（参照 gov-c 15/25、2/3）→
   同树清 pycasbin 旧述 + 重生成 SBOM/NOTICES/清单
   verify 双过。
2. 主线串行合 approval-peer/corefusion3 → P1/P2 回归 →
   B2 裁定落地 + N1-N6 负测 → pc_pending 复数 4/11 量级
   不回退。
3. Space 后加最终负测在 1-2 后全量跑（分片 B 面）。

阻塞项：四线未合（14.1）；cyclonedx_py 缺件本片未复核
（verify-only 不依赖该件且已实跑通过，不冒充全链可用）。
未动主树/固定名/staging/releases/latest，未正式发布，
enterprise/ee/云未触。

## 15. 第十五批分片 C 复核（2026-12-19，backend-five15/verify-20261219 @ff1f59fe）

口径不变：Hughes 全部批准、自己解决；唯一总纲、不要补丁重叠、
双引擎、Space 后加。已合才核销，未合只登记不双改。本片零代码
改动，只更新本登记表。隔离 sparse worktree
`YHD-backend-five15-verify`，基线 integration `ff1f59fe` 与派单
一致，主树未碰。实盘发现：核查期间 integration 已越过基线
推进——治理接管合并 `a2a5671f` 已入 integration，其后 global23
再推进至 `72f70293`（五词计数与 SBOM 组件数复数与 `a2a5671f`
逐数相同）。故本节双基线登记：对基线 `ff1f59fe` 的祖先核
（派单口径）+ 对现 integration 的核销复数（实盘口径），
不以基线未合冒充现况未合。

### 15.1 祖先核（merge-base --is-ancestor）

对基线 `ff1f59fe`：九线全部非祖先。

| 项 | tip | 对 ff1f59fe | 对现 integration（a2a5671f→72f70293） |
|---|---|---|---|
| corefusion3/approval-peer-20261219 | `5096a395` | 非祖先；merge-base `351a257e`，ahead 1 / behind 404 | 原分支仍非祖先；等价件 `f215b189`（同题 approval card delete/invalidate + peer-run audit）已随接管线入 |
| corefusion3/merge-20261219 | `682ebac8` | 非祖先；merge-base `e64fdb4b`，ahead 9 / behind 391 | 原分支仍非祖先；session 件以 `0de17dd6`、approval 件以 `f215b189` 入 |
| governance/merge-20261219b | `d28557f5` | 非祖先；merge-base `e64fdb4b`，ahead 17 / behind 391 | 原分支仍非祖先 |
| governance/merge-20261219c | `487cd1d7` | 非祖先；merge-base `e060a274`，ahead 44 / behind 305 | 原分支仍非祖先 |
| governance-takeover/api196-20261219 | `e7f04d17` | 非祖先；merge-base `60c31896`，ahead 1 / behind 30 | 祖先，已合 |
| governance-takeover/authority-sidecar-20261219 | `0763e368` | 非祖先；merge-base `60c31896`，ahead 1 / behind 30 | 祖先，已合 |
| governance-takeover/corefusion3-20261219 | `e1d51a94` | 非祖先；merge-base `60c31896`，ahead 4 / behind 30 | 祖先，已合 |
| governance-takeover/delete-old-20261219 | `4b3f6dbd` | 非祖先；merge-base `60c31896`，ahead 4 / behind 30 | 祖先，已合（含 `78df1f64` 删 Casbin shadow + taskiq 模块、`d27d209c` LocalScheduler 单宿主） |
| governance-takeover/merge-20261219 | `a2a5671f`（派单时 `714c5537`，其后推进） | 非祖先；merge-base `ff1f59fe`，ahead 19 / behind 0 | 祖先，已合（`714c5537` 亦为现 integration 祖先） |

结论：旧四线 tip 与十四批 §14.1 逐一相同、原分支不合入
（内容等价件已由治理接管线带入，重复合旧分支即双改/重叠，
不得再合）；治理接管五线已合，taskiq 删除 / Casbin shadow
退役 / oss 清单 / SBOM 重生成四项进入可核销态，15.2/15.3
按现 integration 复数核销。PC B2 仍未做（15.3），为唯一
PC 代码剩余项。

### 15.2 计数（口径 A，§0 定义路径集，git grep 对象库）

| 词 | 基线 ff1f59fe | §14.2（60c31896） | 现 integration a2a5671f / 72f70293 | governance-c 487cd1d7 | governance-b d28557f5 | approval-peer / corefusion3 |
|---|---|---|---|---|---|---|
| taskiq | 29 文件 / 201 行 | 28 / 200 | 16 / 26 | 15 / 25 | 16 / 27 | 28 / 200 |
| casbin（全词） | 17 / 189 | 17 / 189 | 17 / 103 | 15 / 103 | 14 / 101 | 16 / 189 |
| casbin_shadow | 9 / 72 | 9 / 72 | 3 / 4 | 2 / 3 | 2 / 3 | 9 / 72 |
| JARVIS_CASBIN | 7 / 24 | 7 / 24 | 1 / 2 | 2 / 3 | 2 / 3 | 7 / 24 |
| pc_pending | 4 / 11 | 4 / 11 | 4 / 11 | 3 / 9 | 0 / 0 | 0 / 0 |

- 基线 taskiq +1 文件 / +1 行已定位根因：十四批 C deadcode
  新增 `tests/test_backend_five14_deadcode.py` 一行注释提及
  taskiq 核销面，属注释增行，非功能回退；其余四词与 §14.2
  逐数不变。
- 现 integration 核销：taskiq 16/26 逐行核均为「已删」注释、
  负测断言（无 import / 旧 env 无作用）与登记串，功能面
  （import/注册/依赖/开关）为 0；casbin_shadow 3/4 为两处
  权威登记串 + 一处治理登记注释 + 负测 env 一行，功能面 0；
  JARVIS_CASBIN 1/2 仅负测 env 两行，生产开关面 0；
  casbin 全词 17/103 为 pycasbin 引擎保留面（与 gov-c
  103 行同量级）；pc_pending 4/11 与基线逐数不变，PC 聚合
  未回退。gov-c / gov-b / approval-peer / corefusion3 五词
  计数与十四批完全一致（pc_pending 0 系基线早于 PC 聚合，
  §0 警告不变）。

### 15.3 PC B2 / oss / SBOM 现状

- B2 仍唯一 PC 代码剩余项：现 integration
  `src/permission_center/service.py:839-846`
  `evaluate(create_request=True)` 建单仍不透传 `resource`，
  「透传 resource」或「明示保持通用单语义」二选一仍待裁定
  写死。approval 内容等价件已入（15.1），§14.4 序 2 的
  前置条件已满足：B2 裁定 + P1/P2 回归 + N1-N6 负测可串行
  派单，pc_pending 复数基准 4/11 不回退；本片纯登记不双改。
- oss-registry.yaml：基线残留 taskiq 主登记 :217、pycasbin
  :414、taskiq-dependencies 登记 :1070（§14.3 后 oss 增行
  移位，条目未清）；现 integration taskiq /
  taskiq-dependencies 登记已删（grep 零命中），仅余
  pycasbin :380 引擎保留条目，旧述已更新为「影子层/env
  回滚已删、casbin_decision 双判取交集」。oss 核销完成，
  无残留待清。
- SBOM docs/compliance/sbom-cyclonedx.json：基线 265 组件
  （§14.3 时 263，+2），本片在基线树实跑
  `python3 scripts/generate_sbom.py --verify-only` rc=0：
  265 = requirements.txt 钉 195 + native 7 + 五家移植 42 +
  双引擎 21 精确匹配；uv.lock 271 包、76 包仅在 lock 的
  漂移警告为既有。现 integration 248 组件（接管线删
  taskiq/langgraph 等依赖后重生成），在接管合并树
  `YHD-govtake-merge` 只读实跑同命令 rc=0：248 = 钉 177 +
  native 7 + 移植 43 + 双引擎 21 精确匹配；uv.lock 249 包、
  72 包漂移警告既有。SBOM 核销完成，不再待治理合并后
  单点重生成。

### 15.4 阻塞与下一步

1. B2 二选一裁定落地 + P1/P2 回归 + N1-N6 负测（前置已
   满足，串行派单；pc_pending 4/11 基准不回退）。
2. 旧四线原分支归档不合（等价件已入，防双改重叠）。
3. Space 后加最终负测全量跑。

阻塞项：仅 B2 裁定未下；四线未合阻塞已由治理接管线解除。
cyclonedx_py 缺件本片未复核（verify-only 不依赖该件且
双树实跑通过，不冒充全链可用）。未动主树/固定名/staging/
releases/latest，未正式发布，enterprise/ee/云未触。

## 16. 第十六批分片 C PC B2 串行 + 核销（2026-12-19，backend-five16/verify-20261219 @d535267a）

口径不变：Hughes 全部批准、自己解决；唯一总纲、不要补丁重叠、
双引擎、Space 后加。基线 integration `d535267a`（十五批合并
HEAD，实盘 integration 已再推进，本片按派单基线隔离 sparse
worktree `YHD-backend-five16-verify` 串行执行，主树未碰）。
PC B2 前置已满足（§15.3：approval 等价件已入、B1 回填已在
六批落地），本片实查可做并已做，不再登记阻塞。

### 16.1 B2 裁定与落地（二选一写死：透传 resource）

- 裁定：`evaluate(create_request=True)` 建单**透传
  `resource`**，不保持通用单语义。理由：evaluate 已收到
  resource，静默丢弃把资源绑单降格为通用单——批准可被
  通用消费（`resource IS NULL` 分支）偷走，且与实际资源
  脱钩；透传是唯一不丢绑定的单权威口径。
- 落地：`src/permission_center/service.py` evaluate 建单
  调用加 `resource=resource` 一参（+裁定注释）。space 不在
  evaluate 解析，由 `create_approval_request` 的 B1 单点
  回填（`resolve_bot_space` 唯一绑定真相）决定；消费/认领
  既有 resource+space 全等匹配、B3/B5/B6 不变，不新造
  账本/判定/API。§6 清单 B1-B6 至此全闭（B4 审计 space
  字段六批已在）。
- 负测先行（N5）：新测
  `tests/test_backend_five16_pc_b2.py` 3 测先红 2
  （`req["resource"] is None` 证丢弃）后绿 3——绑 Space
  bot 建单 resource 透传 + space=B1 回填、通用/错资源/
  错 Space 消费零命中零副作用、resource+space 全等消费
  一次；无 resource 仍通用单（space 回填不变、通用消费
  成立）；未绑 bot resource 透传、space 保持 `""` legacy
  标记不伪造归属。
- 回归（P1/P2 口径）：新测 + `test_b06_pc_center_aggregation`
  + `test_permission_center` + `test_b06_apr_space_isolation`
  35 passed；`tests/gateway/test_approval_delete_invalidate`
  17 passed。全量套件未跑。

### 16.2 taskiq / casbin_shadow 功能面归零复数（口径 A，基线 d535267a）

| 词 | 基线 d535267a | §15.2 现 integration（a2a5671f/72f70293） |
|---|---|---|
| taskiq | 18 文件 / 28 行 | 16 / 26 |
| casbin（全词） | 17→18 文件 / 104 行 | 17 / 103 |
| casbin_shadow | 3 / 4 | 3 / 4 |
| JARVIS_CASBIN | 1 / 2 | 1 / 2 |
| pc_pending | 4 / 11 | 4 / 11 |

- taskiq +2 文件 / +2 行、casbin +1/+1 均为注释/登记串增行
  （`config/docker.env` LocalScheduler 注释、十五批 deadcode
  测试注释等），逐行核 28 行全为「已删」注释、负测断言
  （无 import / 旧 env 无作用）与登记串；import/注册/依赖/
  开关功能面为 0（src+pyproject+requirements+uv.lock+
  oss-registry 命中全为注释/登记串）。
- casbin_shadow 3/4、JARVIS_CASBIN 1/2 与 §15.2 逐数不变，
  功能面 0；casbin 全词为 pycasbin 引擎保留面。oss-registry
  taskiq 零命中，仅余 pycasbin :380 引擎条目。pc_pending
  4/11 不回退，PC 聚合完整。

### 16.3 SBOM verify

本树实跑 `python scripts/generate_sbom.py --verify-only`
rc=0：250 组件 = requirements.txt 钉 177 + native 7 +
五家移植 44 + 双引擎 22 精确匹配（§15.3 现 integration
248，+2 为其后移植/双引擎增件）。SBOM 核销完成。

### 16.4 剩余

PC B2 闭环后，本登记表串行项全清：taskiq 删除、Casbin
shadow 退役、oss 清单、SBOM、PC 回填 B1-B6 + N1-N6
（N1-N4/N6 六批回填负测、N5 本片）均已核销。剩余为
Space 后加最终负测全量（他片）与旧四线原分支归档不合
（§15.4，防双改）。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee/云未触。
