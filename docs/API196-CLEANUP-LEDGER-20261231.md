# API196 独立清理台账（2026-12-31 程序化普查）

基线：`recovery/ci-root-cause-20261231` @ `0d6b105f`（~/workspace/recovery/jarvis-baseline-20261231）。
依据：programme/API196-REGISTRY-20261219.md（198 ops 登记）、API196-FIRST-BATCH-20261220.md、docs/API196-{DELETE-LIST,DEPRECATE13-EVIDENCE,RETAIN50-RECHECK}-20261225.md。
铁律：先迁移后删、禁批量删；本台账不构成删除授权，删除仍须零调用观察+Hughes 批准。

## 普查方法（QG 可复跑）

- 登记表逐行解析 198 ops（retain 50 / deprecate 13 / delete-after-approval 135，与登记表合计一致）。
- 现行 openapi.yaml：970 paths / 1132 ops / deprecated 0；13 组前缀现行仅 /v1/auth 4 + /v1/selfmod 8 = 12 ops。
- 实现存在性双查：openapi (method,path) + src/libs/core/sdk APIRouter 前缀×装饰器重构（1099 路由）。
- 调用方：git ls-files 全树逐 op 正则（{param} 通配单段、尾边界），分类 FE=ui2-clean+frontend/src+console-src（不含 generated 客户端）、BE=src/libs/core/sdk/scripts、TEST=tests/、OTHER=其余；openapi/generated 不计。计数为引用处数非调用次数。
- 局限：动态拼接路径字面扫描漏检（selfmod 6 条已人工核 ui2 拼接真调用，见下）；模板正则对 /v1/accounts/{principal} 类会把静态兄弟段误计（BE/OTHER 虚高）；外部调用方不在代码内；运行时 api_usage 计数未取（无生产流量，测试流量不冒充）。
- 复跑：解析登记表→openapi 双查→全树正则计数，脚本逻辑如上；QG 核对点：198=12+186、absent FE 引用=0、present 12 条 handler 行号可 grep。

## 真计数对账（不凭旧数）

| 口径 | 数 |
|---|---|
| 登记 ops | 198 |
| 现行存活 | 12（auth 4 + selfmod 8） |
| 已缺席（已删核销） | 186（delete-after-approval 129 + retain 44 + deprecate 13） |
| 缺席面 FE 引用 | 0 ops / 0 处（前端无断链） |
| 缺席面 BE/TEST/OTHER 残留引用 | BE 450 处 / TEST 390 处 / OTHER 452 处（含 404 钉、注释、陈旧文档、模板误计，非调用方） |
| deprecated 标记 | openapi 0、src deprecated=True 0（存活面已转正式面） |

注：派单称「196/102」，既有登记与基线文档中未找到 102 口径定义；本台账以程序化真计数 198/12/186 为准，102 待派单方澄清，不凭旧数凑数。

## 存活 12 ops 逐接口台账

| 方法 | 路径 | 实现 | 调用方 FE/BE/TEST | 替代 | 权限( handler 关键词) | 数据 | 测试 | 迁移步骤 | 删除条件 |
|---|---|---|---|---|---|---|---|---|---|
| POST | `/v1/auth/device` | src/gateway/device_sessions.py:293 auth_device | 0/5/18 | 无（零账号设备令牌 canonical） | principal,token,403 | store,registry | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof37.py, tests/observability/test_oldapi_delete_proof5.py | 不迁：零账号 canonical 面 | 不删：canonical；同上四件齐才可议 |
| POST | `/v1/auth/local-session` | src/gateway/auth.py:1806 auth_local_session | 1/37/20 | 无（回环静默会话 canonical） | require_,Depends(,principal,owner,token,permission,403 | 无显式关键词 | tests/desktop/test_tray_zero_account.py, tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof37.py | 不迁：零账号 canonical 面 | 不删：canonical；同上四件齐才可议 |
| POST | `/v1/auth/logout` | src/gateway/auth.py:1951 auth_logout | 0/9/33 | 无 | principal,token | 无显式关键词 | tests/desktop/test_desktop_auto_login.py, tests/gateway/test_login_page_copy.py, tests/gateway/test_loopback_defaults_and_host_guard.py | 不迁：零账号 canonical 面 | 不删：canonical；同上四件齐才可议 |
| GET | `/v1/auth/me` | src/gateway/auth.py:1857 auth_me | 0/40/45 | 无（当前主体 canonical） | require_,Depends(,principal,token,permission,403 | 无显式关键词 | tests/gateway/test_account_scope_three_layers.py, tests/gateway/test_account_self_register_recovery.py, tests/gateway/test_account_wording.py | 不迁：零账号 canonical 面 | 不删：canonical；同上四件齐才可议 |
| GET | `/v1/selfmod/proposals` | src/gateway/selfmod.py:197 list_proposals | 1/0/2 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token,403 | file | tests/observability/test_api_usage_observation.py, tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals` | src/gateway/selfmod.py:210 propose | 1/0/2 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token,403 | file | tests/observability/test_api_usage_observation.py, tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| GET | `/v1/selfmod/proposals/{proposal_id}` | src/gateway/selfmod.py:249 get_proposal | 0/0/2 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token | 无显式关键词 | tests/test_api196_dynamic_frontend_refs.py, tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals/{proposal_id}/confirm-promote` | src/gateway/selfmod.py:308 confirm_promote | 0/0/1 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token | Path(,file | tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals/{proposal_id}/confirm-test` | src/gateway/selfmod.py:269 confirm_test | 0/0/1 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token | Path(,file | tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals/{proposal_id}/finalize` | src/gateway/selfmod.py:324 finalize | 0/0/1 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token | Path(,file | tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals/{proposal_id}/rollback` | src/gateway/selfmod.py:350 rollback | 0/0/1 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner | 无显式关键词 | tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |
| POST | `/v1/selfmod/proposals/{proposal_id}/run-on-copy` | src/gateway/selfmod.py:285 run_on_copy | 0/0/1 | 无（selfmod 确认链正式面，2026-12-20 动态拼接真调用核实后转 retain） | require_,Depends(,principal,owner,token | Path(,file | tests/test_pages35_migration.py | 不迁：ui2 动态拼接真调用（confirm-test/run-on-copy/confirm-promote/finalize/rollback 等），为 canonical 面 | 不删：有真调用方；删须先建替代面+迁 FE+零调用观察+Hughes 批准 |

## 已缺席 186 ops 逐接口核销（实现/权限/数据均已随面删除，不复活）

迁移步骤统一：已完成（调用方已迁替代面或面冻结退役，FE 引用现为 0）；删除条件统一：已删核销，残留 BE/TEST/OTHER 引用为 404 钉/注释/陈旧文档/模板误计，清理残留引用须逐项核、禁批量删。

| 方法 | 路径 | 原分档 | 实现 | 调用方 FE/BE/TEST/OTHER | 替代接口（登记表） | 权限/数据 | 测试引用 |
|---|---|---|---|---|---|---|---|
| POST | `/v1/a2a/backup/drill` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| GET | `/v1/a2a/backup/drills` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | — |
| GET | `/v1/a2a/backup/list` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| POST | `/v1/a2a/backup/offsite` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | — |
| POST | `/v1/a2a/backup/offsite/trigger` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | — |
| POST | `/v1/a2a/backup/restore` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| POST | `/v1/a2a/backup/restore-latest` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| POST | `/v1/a2a/backup/run-now` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| GET | `/v1/a2a/backup/status` | retain | 缺席(openapi+装饰器双查) | 0/0/2/2 | 待建 /v1/backup（现与 accounts/backup、cloud-backup 重复面） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/a2a/digest/ensure` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/briefing | 已随面删除 | — |
| GET | `/v1/a2a/digest/today` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/briefing | 已随面删除 | — |
| GET | `/v1/a2a/dispatch/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/tasks + /v1/team | 已随面删除 | — |
| POST | `/v1/a2a/dispatch/submit` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/tasks + /v1/team | 已随面删除 | — |
| GET | `/v1/a2a/errors/humanize` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/diagnostics 扩展 | 已随面删除 | — |
| POST | `/v1/a2a/invites` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无（零账号，邀请表面冻结） | 已随面删除 | — |
| GET | `/v1/a2a/invites/{token}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无（零账号，邀请表面冻结） | 已随面删除 | — |
| POST | `/v1/a2a/invites/{token}/redeem` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无（零账号，邀请表面冻结） | 已随面删除 | — |
| GET | `/v1/a2a/mainline` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/dashboard | 已随面删除 | — |
| POST | `/v1/a2a/memory/import` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| POST | `/v1/a2a/memory/import-json` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| GET | `/v1/a2a/memory/recall` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| GET | `/v1/a2a/notifications` | retain | 缺席(openapi+装饰器双查) | 0/0/5/5 | /v1/inbox + /v1/push | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof41.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/a2a/notifications` | retain | 缺席(openapi+装饰器双查) | 0/0/5/5 | /v1/inbox + /v1/push | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof41.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/a2a/notifications/ack-all` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | /v1/inbox + /v1/push | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| DELETE | `/v1/a2a/notifications/{notice_id}` | retain | 缺席(openapi+装饰器双查) | 0/0/5/6 | /v1/inbox + /v1/push | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| POST | `/v1/a2a/notifications/{notice_id}/ack` | retain | 缺席(openapi+装饰器双查) | 0/0/1/2 | /v1/inbox + /v1/push | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py |
| GET | `/v1/a2a/overview` | deprecate | 缺席(openapi+装饰器双查) | 0/1/2/3 | /v1/dashboard | 已随面删除 | tests/test_backend_five21_space_negtests.py |
| GET | `/v1/a2a/plugins/lazy-status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/plugins + /v1/external-plugins | 已随面删除 | — |
| POST | `/v1/a2a/plugins/{plugin_id}/ensure-loaded` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/plugins + /v1/external-plugins | 已随面删除 | — |
| GET | `/v1/a2a/push/contract` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/push | 已随面删除 | — |
| GET | `/v1/a2a/recovery/entry` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/recovery | 已随面删除 | — |
| POST | `/v1/a2a/recovery/reminder-ack` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/recovery | 已随面删除 | — |
| GET | `/v1/a2a/routines/missed-rule` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/routines | 已随面删除 | — |
| GET | `/v1/a2a/settings` | retain | 缺席(openapi+装饰器双查) | 0/0/12/11 | /v1/settings | 已随面删除 | tests/observability/test_api_usage_observation.py, tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof24.py |
| PUT | `/v1/a2a/settings` | retain | 缺席(openapi+装饰器双查) | 0/0/12/11 | /v1/settings | 已随面删除 | tests/observability/test_api_usage_observation.py, tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof24.py |
| GET | `/v1/a2a/startup-check` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/startup + /v1/status | 已随面删除 | — |
| POST | `/v1/a2a/sync/record` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/sync | 已随面删除 | — |
| GET | `/v1/a2a/sync/state` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/sync | 已随面删除 | — |
| GET | `/v1/a2a/usage/bot/{bot_id}` | retain | 缺席(openapi+装饰器双查) | 0/0/7/3 | /v1/usage + /v1/cost | 已随面删除 | tests/test_api196_retain50_recheck.py, tests/test_backend_five20_space_negtests.py, tests/test_backend_five9_space_negtests.py |
| POST | `/v1/a2a/usage/caps` | retain | 缺席(openapi+装饰器双查) | 0/0/4/4 | /v1/usage + /v1/cost | 已随面删除 | tests/test_api196_retain50_recheck.py, tests/test_backend_five20_space_negtests.py, tests/test_backend_five9_space_negtests.py |
| GET | `/v1/a2a/usage/caps/{bot_id}` | retain | 缺席(openapi+装饰器双查) | 0/0/6/4 | /v1/usage + /v1/cost | 已随面删除 | tests/test_api196_retain50_recheck.py, tests/test_backend_five20_space_negtests.py, tests/test_backend_five9_space_negtests.py |
| POST | `/v1/a2b/approvals/verify` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/approvals-center | 已随面删除 | — |
| POST | `/v1/a2b/bots/{bot_id}/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/workbench | 已随面删除 | — |
| POST | `/v1/a2b/clarify/check` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待迁 /v1/chat 澄清契约 | 已随面删除 | — |
| GET | `/v1/a2b/clarify/threshold` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待迁 /v1/chat 澄清契约 | 已随面删除 | — |
| POST | `/v1/a2b/clarify/threshold` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待迁 /v1/chat 澄清契约 | 已随面删除 | — |
| POST | `/v1/a2b/delegate` | retain | 缺席(openapi+装饰器双查) | 0/0/4/3 | /v1/team + /v1/approvals | 已随面删除 | tests/gateway/test_h2_config_consumption.py, tests/observability/test_api_usage_observation.py, tests/test_api196_retain50_recheck.py |
| GET | `/v1/a2b/delegations/{approval_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/team + /v1/approvals | 已随面删除 | — |
| POST | `/v1/a2b/devices/register` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/lan-access + /v1/cross-device | 已随面删除 | — |
| POST | `/v1/a2b/devices/route` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/lan-access + /v1/cross-device | 已随面删除 | — |
| GET | `/v1/a2b/digest/evening` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/briefing | 已随面删除 | — |
| POST | `/v1/a2b/digest/evening/ensure` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/briefing | 已随面删除 | — |
| POST | `/v1/a2b/files/classify` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/files | 已随面删除 | — |
| GET | `/v1/a2b/files/group` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/files | 已随面删除 | — |
| POST | `/v1/a2b/files/group` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/files | 已随面删除 | — |
| POST | `/v1/a2b/human-decision` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/inbox + /v1/approvals-center | 已随面删除 | — |
| GET | `/v1/a2b/human-waits` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/inbox + /v1/tasks | 已随面删除 | — |
| GET | `/v1/a2b/human-waits/{task_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/inbox + /v1/tasks | 已随面删除 | — |
| POST | `/v1/a2b/migration/export` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/migration | 已随面删除 | — |
| GET | `/v1/a2b/migration/format` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/migration | 已随面删除 | — |
| POST | `/v1/a2b/migration/import` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/migration | 已随面删除 | — |
| GET | `/v1/a2b/notices/audit` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/audit | 已随面删除 | — |
| GET | `/v1/a2b/ops/log` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/ops | 已随面删除 | — |
| POST | `/v1/a2b/participants/record` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/chat + /v1/sessions | 已随面删除 | — |
| GET | `/v1/a2b/participants/{session_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/chat + /v1/sessions | 已随面删除 | — |
| GET | `/v1/a2b/push/events` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/0/0 | /v1/push | 已随面删除 | — |
| POST | `/v1/a2b/push/refresh` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/push | 已随面删除 | — |
| GET | `/v1/a2b/reminders/rest` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/reminders | 已随面删除 | — |
| POST | `/v1/a2b/reminders/rest/enabled` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/reminders | 已随面删除 | — |
| POST | `/v1/a2b/reminders/rest/ensure` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/reminders | 已随面删除 | — |
| GET | `/v1/a2b/search` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/search（/v1/knowledge 部分） | 已随面删除 | — |
| GET | `/v1/a2b/tasks/stalled` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/tasks | 已随面删除 | — |
| POST | `/v1/a2b/tasks/{task_id}/material-supplied` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/1/1 | /v1/tasks | 已随面删除 | tests/test_api196_dynamic_frontend_refs.py |
| POST | `/v1/a2b/tasks/{task_id}/missing-material` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/tasks | 已随面删除 | — |
| POST | `/v1/a2b/tasks/{task_id}/takeover` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/tasks | 已随面删除 | — |
| POST | `/v1/a3m/confirmations` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/approvals-center | 已随面删除 | — |
| POST | `/v1/a3m/confirmations/{confirmation_id}/decide` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/approvals-center | 已随面删除 | — |
| GET | `/v1/a3m/inbox` | deprecate | 缺席(openapi+装饰器双查) | 0/1/0/2 | /v1/inbox | 已随面删除 | — |
| GET | `/v1/a3m/me/assistant` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/profile + /v1/usage | 已随面删除 | — |
| PATCH | `/v1/a3m/me/assistant` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/profile + /v1/usage | 已随面删除 | — |
| GET | `/v1/a3m/me/export` | retain | 缺席(openapi+装饰器双查) | 0/0/4/3 | /v1/profile + /v1/usage | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof38.py, tests/observability/test_oldapi_delete_proof5.py |
| GET | `/v1/a3m/me/key-status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/profile + /v1/usage | 已随面删除 | — |
| GET | `/v1/a3m/me/usage-policy` | retain | 缺席(openapi+装饰器双查) | 0/0/4/3 | /v1/profile + /v1/usage | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof38.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/a3m/owner/absorb-all` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/absorb/{principal}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/absorbed` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/accounts/{principal}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/accounts/{principal}/assistant` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/accounts/{principal}/{kind}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/audit` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/bot-controls` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/bots/{principal}/{bot_id}/collect` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/bots/{principal}/{bot_id}/dispatch` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/bots/{principal}/{bot_id}/pause` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/members` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/absorption-opt-out` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/delete` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/reset-password` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/restore` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/suspend` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/members/{principal}/unlock` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| GET | `/v1/a3m/owner/trash` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3m/owner/trash/purge-expired` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/org + /v1/company-spaces（账号树/密码类无替代，零账号冻结） | 已随面删除 | — |
| POST | `/v1/a3s/export/by-type` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/export | 已随面删除 | — |
| GET | `/v1/a3s/export/file-list` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/export | 已随面删除 | — |
| GET | `/v1/a3s/export/tasks` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/export | 已随面删除 | — |
| POST | `/v1/a3s/group/guard` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/governance + /v1/policy | 已随面删除 | — |
| GET | `/v1/a3s/group/guard/policy` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/governance + /v1/policy | 已随面删除 | — |
| GET | `/v1/a3s/memory/corrections` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| POST | `/v1/a3s/memory/corrections` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| DELETE | `/v1/a3s/memory/corrections/{entry_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| PATCH | `/v1/a3s/memory/corrections/{entry_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| GET | `/v1/a3s/memory/recall` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| POST | `/v1/a3s/memory/remember` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/memory | 已随面删除 | — |
| GET | `/v1/a3s/models/custom` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/models + /api/v2/model-hub | 已随面删除 | — |
| POST | `/v1/a3s/models/custom` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/models + /api/v2/model-hub | 已随面删除 | — |
| GET | `/v1/a3s/models/custom/backup-view` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/0/0 | /v1/models + /api/v2/model-hub | 已随面删除 | — |
| DELETE | `/v1/a3s/models/custom/{endpoint_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/0/0 | /v1/models + /api/v2/model-hub | 已随面删除 | — |
| POST | `/v1/a3s/models/custom/{endpoint_id}/confirm` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/models + /api/v2/model-hub | 已随面删除 | — |
| POST | `/v1/a3s/upgrade/auto-rollback` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/2/0/0 | /v1/upgrade | 已随面删除 | — |
| GET | `/v1/a3s/upgrade/auto-rollback/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/upgrade | 已随面删除 | — |
| GET | `/v1/a3s/upgrade/rollback-records` | deprecate | 缺席(openapi+装饰器双查) | 0/0/3/3 | /v1/upgrade | 已随面删除 | tests/test_api196_rollback_records_upgrade_surface.py, tests/test_beauty3_batch1_guards.py |
| GET | `/v1/a3s/usage/cap-policy` | retain | 缺席(openapi+装饰器双查) | 0/0/1/5 | /v1/usage | 已随面删除 | tests/test_api196_retain50_recheck.py |
| GET | `/v1/a3s/usage/owner-cap` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/usage | 已随面删除 | — |
| POST | `/v1/a3s/usage/owner-cap` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/usage | 已随面删除 | — |
| POST | `/v1/a3s/voice/command` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/voice | 已随面删除 | — |
| GET | `/v1/a3s/voice/pending` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/voice | 已随面删除 | — |
| POST | `/v1/a3s/voice/pending/{confirmation_id}/cancel` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/voice | 已随面删除 | — |
| POST | `/v1/a3s/voice/pending/{confirmation_id}/confirm` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/voice | 已随面删除 | — |
| GET | `/v1/a3s/voice/voiceprint-status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/voice | 已随面删除 | — |
| POST | `/v1/accounts` | retain | 缺席(openapi+装饰器双查) | 0/52/25/39 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/auth_fixture.py, tests/company_space/test_p1_casbin_member_policy.py, tests/gateway/test_account_password_change.py |
| POST | `/v1/accounts/activate` | retain | 缺席(openapi+装饰器双查) | 0/16/3/3 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/auth_fixture.py, tests/test_api196_retain50_recheck.py, tests/test_ci_h_legacy_scripts_20261221.py |
| POST | `/v1/accounts/backup/export` | retain | 缺席(openapi+装饰器双查) | 0/0/21/4 | 待建 /v1/backup | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof12.py, tests/observability/test_oldapi_delete_proof13.py |
| POST | `/v1/accounts/backup/import` | retain | 缺席(openapi+装饰器双查) | 0/0/14/4 | 待建 /v1/backup | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof13.py, tests/observability/test_oldapi_delete_proof15.py |
| POST | `/v1/accounts/backup/import-existing` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/3 | 待建 /v1/backup | 已随面删除 | — |
| GET | `/v1/accounts/cloud-backup` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/3 | 待建 /v1/backup | 已随面删除 | — |
| POST | `/v1/accounts/cloud-backup/restore` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup | 已随面删除 | — |
| PUT | `/v1/accounts/cloud-backup/retention` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup | 已随面删除 | — |
| POST | `/v1/accounts/cloud-backup/snapshots` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup | 已随面删除 | — |
| DELETE | `/v1/accounts/cloud-backup/snapshots/{snapshot_id}` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/backup | 已随面删除 | — |
| POST | `/v1/accounts/delete-my-data` | retain | 缺席(openapi+装饰器双查) | 0/0/12/4 | /v1/privacy（核销后） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof12.py, tests/observability/test_oldapi_delete_proof14.py |
| POST | `/v1/accounts/export/all` | retain | 缺席(openapi+装饰器双查) | 0/0/12/7 | 待建 /v1/export | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof12.py, tests/observability/test_oldapi_delete_proof14.py |
| POST | `/v1/accounts/me/delete-account` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/privacy（核销后） | 已随面删除 | — |
| POST | `/v1/accounts/migrate` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/3 | 待建 /v1/migration | 已随面删除 | — |
| POST | `/v1/accounts/migrate/rollback` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/1 | 待建 /v1/migration | 已随面删除 | — |
| POST | `/v1/accounts/org-export` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/1/0 | 待建 /v1/export | 已随面删除 | tests/test_w5_s5_authorization.py |
| POST | `/v1/accounts/recovery/local` | retain | 缺席(openapi+装饰器双查) | 0/0/17/5 | 待建 /v1/recovery | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof12.py, tests/observability/test_oldapi_delete_proof14.py |
| POST | `/v1/accounts/recovery/reset` | retain | 缺席(openapi+装饰器双查) | 0/15/13/9 | 待建 /v1/recovery | 已随面删除 | tests/gateway/test_account_recovery_legacy_upgrade.py, tests/gateway/test_account_root_init_recovery.py, tests/gateway/test_account_self_register_recovery.py |
| POST | `/v1/accounts/recovery/rotate` | deprecate | 缺席(openapi+装饰器双查) | 0/1/3/6 | 待建 /v1/recovery | 已随面删除 | tests/gateway/test_account_recovery_legacy_upgrade.py, tests/gateway/test_account_self_register_recovery.py |
| POST | `/v1/accounts/register` | retain | 缺席(openapi+装饰器双查) | 0/28/13/10 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/auth_fixture.py, tests/company_space/test_p1_casbin_member_policy.py, tests/gateway/test_account_root_init_recovery.py |
| POST | `/v1/accounts/restore/items` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/1/0/0 | 待建 /v1/backup | 已随面删除 | — |
| POST | `/v1/accounts/self-register` | retain | 缺席(openapi+装饰器双查) | 0/14/8/14 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/auth_fixture.py, tests/company_space/test_p1_casbin_member_policy.py, tests/gateway/test_account_self_register_recovery.py |
| GET | `/v1/accounts/self-registration` | retain | 缺席(openapi+装饰器双查) | 0/14/5/10 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/gateway/test_account_wording.py, tests/test_api196_retain50_recheck.py |
| PATCH | `/v1/accounts/self-registration` | retain | 缺席(openapi+装饰器双查) | 0/14/5/10 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/gateway/test_account_wording.py, tests/test_api196_retain50_recheck.py |
| POST | `/v1/accounts/unassigned/assign` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/export 认领面（global_legacy 认领同域） | 已随面删除 | — |
| GET | `/v1/accounts/unassigned/items` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 待建 /v1/export 认领面（global_legacy 认领同域） | 已随面删除 | — |
| GET | `/v1/accounts/{principal}` | retain | 缺席(openapi+装饰器双查) | 0/145/76/109 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/auth_fixture.py, tests/company_space/test_p1_casbin_member_policy.py, tests/gateway/test_account_password_change.py |
| POST | `/v1/accounts/{principal}/activation-code` | deprecate | 缺席(openapi+装饰器双查) | 0/0/1/4 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/gateway/test_account_scope_three_layers.py |
| PATCH | `/v1/accounts/{principal}/status` | retain | 缺席(openapi+装饰器双查) | 0/14/3/4 | 无（零账号：注册/激活/成员表面冻结；内部 principal 保留） | 已随面删除 | tests/gateway/test_account_password_change.py, tests/test_api196_retain50_recheck.py |
| GET | `/v1/accounts/{principal}/usage` | retain | 缺席(openapi+装饰器双查) | 0/26/2/9 | /v1/usage | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof39.py |
| GET | `/v1/accounts/{principal}/usage/events` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/4 | /v1/usage | 已随面删除 | — |
| GET | `/v1/auth/config` | retain | 缺席(openapi+装饰器双查) | 0/11/20/23 | /v1/settings | 已随面删除 | tests/auth_fixture.py, tests/gateway/test_account_recovery_legacy_upgrade.py, tests/gateway/test_account_root_init_recovery.py |
| GET | `/v1/auth/idle-lock` | retain | 缺席(openapi+装饰器双查) | 0/0/4/2 | 待迁 /v1/settings 安全区（本机锁能力保留） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof43.py, tests/observability/test_oldapi_delete_proof5.py |
| PUT | `/v1/auth/idle-lock/settings` | retain | 缺席(openapi+装饰器双查) | 0/0/3/2 | 待迁 /v1/settings 安全区（本机锁能力保留） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py, tests/observability/test_oldapi_delete_proof6.py |
| POST | `/v1/auth/lock` | retain | 缺席(openapi+装饰器双查) | 0/0/2/2 | 待迁 /v1/settings 安全区（本机锁能力保留） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/auth/login` | retain | 缺席(openapi+装饰器双查) | 0/90/18/39 | 无（零账号表面冻结；内部 principal/localhost 围栏保留） | 已随面删除 | tests/auth_fixture.py, tests/gateway/test_account_password_change.py, tests/gateway/test_account_root_init_recovery.py |
| POST | `/v1/auth/logout-all` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无（零账号表面冻结；内部 principal/localhost 围栏保留） | 已随面删除 | — |
| POST | `/v1/auth/refresh` | retain | 缺席(openapi+装饰器双查) | 0/0/2/3 | 无（零账号表面冻结；内部 principal/localhost 围栏保留） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py |
| POST | `/v1/auth/throttle/unlock` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无（零账号表面冻结；内部 principal/localhost 围栏保留） | 已随面删除 | — |
| POST | `/v1/auth/unlock` | retain | 缺席(openapi+装饰器双查) | 0/0/2/2 | 待迁 /v1/settings 安全区（本机锁能力保留） | 已随面删除 | tests/observability/test_oldapi_delete_proof11.py, tests/observability/test_oldapi_delete_proof5.py |
| GET | `/v1/commerce/reserved` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/license 同域（预留口，未接收款） | 已随面删除 | — |
| GET | `/v1/distill/examples` | deprecate | 缺席(openapi+装饰器双查) | 0/0/1/2 | 无正式面（冻结，能力去留待裁） | 已随面删除 | tests/observability/test_api_usage_observation.py |
| POST | `/v1/distill/examples/harvest` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| POST | `/v1/distill/examples/seed` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| DELETE | `/v1/distill/examples/{example_id}` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/4 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| GET | `/v1/distill/examples/{example_id}` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/4 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| POST | `/v1/distill/finetune/export` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| GET | `/v1/distill/finetune/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| POST | `/v1/distill/finetune/submit` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | 无正式面（冻结，能力去留待裁） | 已随面删除 | — |
| GET | `/v1/fleet/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/ops + /v1/kernels | 已随面删除 | — |
| GET | `/v1/pet/settings` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/4 | /v1/avatar-state 部分（Living）；settings 待迁 /v1/settings | 已随面删除 | — |
| PUT | `/v1/pet/settings` | deprecate | 缺席(openapi+装饰器双查) | 0/0/0/4 | /v1/avatar-state 部分（Living）；settings 待迁 /v1/settings | 已随面删除 | — |
| GET | `/v1/pet/wake` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/avatar-state 部分（Living）；settings 待迁 /v1/settings | 已随面删除 | — |
| GET | `/v1/resident-pump/status` | delete-after-approval | 缺席(openapi+装饰器双查) | 0/0/0/0 | /v1/ops + /v1/status | 已随面删除 | — |
| POST | `/v1/slack/events` | retain | 缺席(openapi+装饰器双查) | 0/0/5/4 | /v1/channels | 已随面删除 | tests/gateway/test_slack_mount_s3.py, tests/observability/test_api_usage_observation.py, tests/test_api196_retain50_recheck.py |
| POST | `/v1/slack/interactive` | retain | 缺席(openapi+装饰器双查) | 0/0/3/4 | /v1/channels | 已随面删除 | tests/gateway/test_slack_mount_s3.py, tests/test_api196_retain50_recheck.py |

## 下一步（先迁移后删）

1. 存活 12 条全 canonical，无可迁调用方，首批迁移对象不在存活面内。
2. 首批清理候选：缺席面残留引用逐项分类（404 钉保留、注释/文档订正、allowlist 前缀核销），小批提交、逐批回归，禁批量删。
3. 运行时零调用观察：api_usage 计数积累后对存活面复核，现无生产数据不冒充。
