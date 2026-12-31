# API196 deprecate 13 删除清单证据表（A 片，2026-12-25）

基线：integration/jarvis-2.0 @ ab96c32a5；2026-12-25 后端残留 A 片在 90b4cc677 复核存活 4 项结论不变（行号订正见表）。依据：API-DEPRECATION-REGISTER.md 加速门、
API196-REGISTRY-20261219.md deprecate 13 明细。铁律：Hughes 批前一条不删，本表不删任何 op；
删除须 Hughes 对分批清单一次批准。

## 头条结论

13 ops 中 **9 条已在 legacy 批次（Hughes 2026-12-21 批准）删除**，登记表口径未同步；
**4 条现行存活**，其中 2 条已零调用方、删除就绪，2 条有真实调用方未迁。

## 十查口径（本片实测）

`git grep -I` 全树字面路径 + 尾片段，分类 frontend(ui2-clean/frontend/src) / backend-src /
backend-other(scripts/sdk/libs/core) / tests / docs / openapi / generated-client / release-lock 快照；
动态拼接查：模板字面量 `accounts/${`、`a2a/${`、片段拼接（ui2-clean/index.html、frontend/src 非生成区、
src、scripts）零命中；handler 函数名内部引用查：仅 owner 包装调用；
配置/插件/事件/Worker/定时/构建查：`*.yaml/*.yml/*.toml/*.json`（除 openapi）零命中。
运行时计数口径：`src/observability/api_usage.py` + main.py 预载单写者；本片未取运行时计数
（无生产流量数据，测试流量不冒充），存活 4 条计数对账归 C 片；已删 9 条以 404 回归钉住。

## 逐项表

| # | op | 现行状态 | 替代面 | 调用方证据（十查） | 删除就绪 |
|---|---|---|---|---|---|
| 1 | GET /v1/a2a/overview | 已删 legacy 批5 e78e8e2b7 | GET /v1/dashboard/summary、/v1/owner/overview | 前端 0；后端仅 a2a.py PUSH_CONTRACT 陈旧文案（本片已改指 dashboard/summary）；tests five21 钉 404 | 已删，无需再批 |
| 2 | GET /v1/a3m/inbox | 已删 legacy 批5 e78e8e2b7 | /v1/inbox/*、/v1/approvals-center | 全树仅 inbox.py 模块注释 1 处（本片已订正）；前端/测试 0 | 已删 |
| 3 | GET /v1/a3s/upgrade/rollback-records | 存活 a3s.py:1384，openapi 在位 | 无（/v1/upgrade/* 无 rollback-records） | 前端 ui2-clean/index.html:8110 upgradeRollbackRecords 真调用（90b4cc677 复核行号，ui2-workbench 副本同行；界面片登记，不抢）；scripts/live_backend_e2e.py:135 探针；后端注释 2 处 | **未就绪**：须先双挂 /v1/upgrade/rollback-records（同 handler）+ 界面迁 + 脚本迁 + openapi 重生，再入删除批 |
| 4 | POST /v1/accounts/backup/import-existing | 存活 account_backup.py:5173，与 owner 面双挂同一 handler | POST /v1/owner/backup/import-existing（5172） | 调用方 0（仅定义/注释/生成客户端/openapi）；前端/后端/脚本/测试真实调用均 0 | **就绪**：删 accounts 装饰器一行 + openapi/生成客户端重生 |
| 5 | GET /v1/accounts/cloud-backup | 存活 cloud_backup.py:539/540 双装饰器，与 owner 面双挂同一 handler | GET /v1/owner/cloud-backup | 前端 0；tests five22 原 3 处 GET 本片已迁 owner 面；余仅定义/注释/生成客户端（DELETE snapshots 为另一 op，不在本表） | **就绪**（本片迁移后）：删 accounts 装饰器一行 + 重生 |
| 6 | POST /v1/accounts/recovery/rotate | 已删 legacy 批2（测试注释与 404 钉证） | 内核 rotate_recovery_code + POST /v1/owner/recovery/local 本机交接 | tests 两文件钉 404；scripts/acceptance/local_attack_surface_e2e.py:1113 仍等 200，但该脚本整体陈旧（register/login 亦已删），须整脚本零账号重写，另案登记；docs 7 处陈旧 | 已删 |
| 7 | POST /v1/accounts/{principal}/activation-code | 已删 legacy 批2 | 无（零账号） | tests test_account_scope_three_layers 钉 404；docs 6 处陈旧；前端/后端 0 | 已删 |
| 8 | GET /v1/accounts/{principal}/usage/events | 存活 owner_data.py:663 | GET /v1/owner/usage/events（744，仅查自己） | scripts/acceptance usage_ledger_reconciliation 5 处 + account_tree_e2e 1 处查成员 principal（owner 面语义不等价，不可直迁；两脚本亦含已删 register/login，整体陈旧）；tests five16 查 dave 明细（空间负测语义）；前端 0 | **未就绪**：成员维度明细无替代面；或保留，或先建 owner 子树面再迁 |
| 9 | GET /v1/distill/examples | 已删 legacy 批5（distill.py 整删） | 无（冻结能力） | 全树零引用 | 已删 |
| 10 | DELETE /v1/distill/examples/{example_id} | 已删同上 | 无 | 全树零引用 | 已删 |
| 11 | GET /v1/distill/examples/{example_id} | 已删同上 | 无 | 全树零引用 | 已删 |
| 12 | GET /v1/pet/settings | 已删 legacy 批1+2 79dfeaacc（pet.py 整删） | /v1/avatar-state/config、/v1/settings | 全树零引用 | 已删 |
| 13 | PUT /v1/pet/settings | 已删同上 | 同上 | 全树零引用 | 已删 |

## 本片改动（不删 op）

1. 真缺陷：a2a.py PUSH_CONTRACT 指向已删 /v1/a2a/ws/status 与 /v1/a2a/overview 轮询，
   改为如实标注删除 + 回落 /v1/dashboard/summary。
2. 真缺陷：inbox.py、owner_data.py 陈旧注释指向已删 a3m/inbox、recovery/rotate，订正。
3. 调用方迁移：tests five22 云备份清单 3 处 GET 由 accounts 面迁 owner 面（同 handler 同隔离语义）。
4. 界面调用只登记：ui2-clean rollback-records（上表 #3），未动界面文件。

## 回归

定向测试 five22 cloud_backup 用例（test_cloud_backup_list_delete_and_delegation_owner_gated）
在本机高负载下两次 OOM 未跑通（conftest 拉起 sidecar）；2026-12-25 后端残留 A 片在合并树
90b4cc677 稀疏隔离 worktree 复跑两次仍 OOM（16:35Z load 19.42、16:40Z load 7.03/5min 21.74，
均 exit 137，0 过/0 败/1 OOM 中断，不假绿）；改动文件 py_compile + AST 通过，迁移计数核对
owner GET 3 / accounts GET 0。低负载窗口须复跑该用例后才算回归证据齐备。全量回归与运行时计数对账归协调员/C 片。未验：Windows 真机、生产流量计数、
openapi 重生（本片未改路由面，无需重生）。

## 建议删除批（待 Hughes 一次批准）

- 立即就绪 2 条：#4 import-existing、#5 cloud-backup GET（各删一行装饰器 + openapi/客户端重生）。
- 备面后就绪 1 条：#3 rollback-records（双挂 /v1/upgrade 面 + 界面/脚本迁后）。
- 保留待裁 1 条：#8 usage/events（成员维度无替代）。
- 登记表同步：已删 9 条应从 deprecate 13 划出，剩余候选口径相应下调（协调员汇总时改登记表）。
