# API196 retain 复核对账（B片，2026-12-25）

基线：integration/jarvis-2.0 @ ab96c32a5。依据：API-DEPRECATION-REGISTER.md、
API196-REGISTRY-20261219.md（retain 50）、JOURNAL-api196-observation-closeout-20261220.md
（selfmod 6 转 retain）。Hughes 裁定不变：批准前一条不删，retain 不自动转删除候选；
本表零引用项只登记证据，不构成删除授权。

## 口径与计数闭合

- 复核范围 56 ops = 原 retain 50 + selfmod 6 转 retain（派单称 retain50，
  selfmod6 按 JOURNAL 口径一并复核，表中分开标注小计）。
- 存在性：src/ 全部 APIRouter 前缀+装饰器重构 1123 路由，与 openapi.yaml
  （915 paths）双查；16 ops 两处皆缺席 = 已删核销。
- 引用计数：git grep 全树字面/动态拼接（ui2 request() 拼接按
  tests/test_api196_dynamic_frontend_refs.py 守卫口径重构模板；具体 id 段
  通配、静态兄弟段排除），引用行数非调用次数。同路径多方法共享路径级
  计数，方法级已逐项核 UI2 调用（notifications/settings/selfmod）。
  列：UI2=ui2-clean 宿主，FE源码=frontend/src（不含 generated 生成客户端），
  后端=src/libs/core/sdk（多为注释/allowlist/桌面会话），脚本=scripts/，
  测试=tests/。生成客户端、ui2-workbench 构建副本、docs 不计入引用。
- 分类：已删核销 = handler+openapi 双缺席；零引用候选 = 存续但五类引用
  全零（只登记不删）；其余 retain 仍在用（含仅测试/脚本引用的保留能力面，
  见备注）。

| 范围 | retain仍在用 | 零引用候选（登记不删） | 已删核销 | 合计 |
|---|---|---|---|---|
| 原 retain 50 | 33 | 1 | 16 | 50 |
| selfmod 6 转 retain | 6 | 0 | 0 | 6 |
| 合计 | 39 | 1 | 16 | 56 |

## 逐项对账（56 ops）

| 范围 | 方法 | 路径 | 分类 | UI2 | FE源码 | 后端 | 脚本 | 测试 | handler |
|---|---|---|---|---|---|---|---|---|---|
| retain50 | POST | `/v1/a2a/backup/drill` | retain仍在用 | 1 | 0 | 0 | 0 | 0 | src/gateway/a2a.py:2365 |
| retain50 | GET | `/v1/a2a/backup/list` | retain仍在用 | 1 | 0 | 0 | 0 | 4 | src/gateway/a2a.py:2339 |
| retain50 | POST | `/v1/a2a/backup/restore` | retain仍在用 | 1 | 0 | 0 | 0 | 0 | src/gateway/a2a.py:2349 |
| retain50 | POST | `/v1/a2a/backup/restore-latest` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/a2a.py:2357 |
| retain50 | POST | `/v1/a2a/backup/run-now` | retain仍在用 | 1 | 0 | 0 | 0 | 2 | src/gateway/a2a.py:2389 |
| retain50 | GET | `/v1/a2a/backup/status` | retain仍在用 | 1 | 0 | 0 | 1 | 4 | src/gateway/a2a.py:2334 |
| retain50 | GET | `/v1/a2a/notifications` | retain仍在用 | 2 | 1 | 0 | 6 | 7 | src/gateway/a2a.py:2441 |
| retain50 | POST | `/v1/a2a/notifications` | retain仍在用 | 2 | 1 | 0 | 6 | 7 | src/gateway/a2a.py:2452 |
| retain50 | POST | `/v1/a2a/notifications/ack-all` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/a2a.py:2475 |
| retain50 | DELETE | `/v1/a2a/notifications/{notice_id}` | retain仍在用 | 2 | 0 | 1 | 1 | 2 | src/gateway/a2a.py:2482 |
| retain50 | POST | `/v1/a2a/notifications/{notice_id}/ack` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/a2a.py:2460 |
| retain50 | GET | `/v1/a2a/settings` | retain仍在用 | 2 | 0 | 0 | 0 | 23 | src/gateway/a2a.py:2226 |
| retain50 | PUT | `/v1/a2a/settings` | retain仍在用 | 2 | 0 | 0 | 0 | 23 | src/gateway/a2a.py:2231 |
| retain50 | GET | `/v1/a2a/usage/bot/{bot_id}` | 已删核销 | 0 | 0 | 0 | 0 | 6 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/a2a/usage/caps` | 已删核销 | 0 | 0 | 0 | 0 | 3 | —（handler+openapi双缺席） |
| retain50 | GET | `/v1/a2a/usage/caps/{bot_id}` | 已删核销 | 0 | 0 | 0 | 0 | 5 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/a2b/delegate` | 已删核销 | 0 | 0 | 0 | 0 | 1 | —（handler+openapi双缺席） |
| retain50 | GET | `/v1/a3m/me/export` | retain仍在用 | 1 | 0 | 0 | 0 | 2 | src/gateway/a3m.py:1339 |
| retain50 | GET | `/v1/a3m/me/usage-policy` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/a3m.py:1348 |
| retain50 | GET | `/v1/a3s/usage/cap-policy` | 零引用候选（登记不删） | 0 | 0 | 0 | 0 | 1* | src/gateway/a3s.py:1394 |
| retain50 | POST | `/v1/accounts` | 已删核销 | 0 | 0 | 7 | 48 | 10 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/accounts/activate` | 已删核销 | 0 | 0 | 0 | 16 | 2 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/accounts/backup/export` | retain仍在用 | 1 | 0 | 2 | 23 | 15 | src/gateway/owner_data.py:392 |
| retain50 | POST | `/v1/accounts/backup/import` | retain仍在用 | 0 | 0 | 1 | 15 | 5 | src/gateway/owner_data.py:472 |
| retain50 | POST | `/v1/accounts/delete-my-data` | retain仍在用 | 2 | 0 | 1 | 0 | 4 | src/gateway/account_erasure.py:344 |
| retain50 | POST | `/v1/accounts/export/all` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/data_portability.py:1352 |
| retain50 | POST | `/v1/accounts/recovery/local` | retain仍在用 | 0 | 0 | 0 | 12 | 25 | src/gateway/owner_data.py:579 |
| retain50 | POST | `/v1/accounts/recovery/reset` | 已删核销 | 0 | 0 | 2 | 13 | 12 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/accounts/register` | 已删核销 | 0 | 0 | 1 | 27 | 12 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/accounts/self-register` | 已删核销 | 0 | 0 | 1 | 13 | 7 | —（handler+openapi双缺席） |
| retain50 | GET | `/v1/accounts/self-registration` | 已删核销 | 0 | 0 | 0 | 14 | 3 | —（handler+openapi双缺席） |
| retain50 | PATCH | `/v1/accounts/self-registration` | 已删核销 | 0 | 0 | 0 | 14 | 3 | —（handler+openapi双缺席） |
| retain50 | GET | `/v1/accounts/{principal}` | retain仍在用 | 0 | 0 | 1 | 34 | 12 | src/gateway/owner_data.py:626 |
| retain50 | PATCH | `/v1/accounts/{principal}/status` | 已删核销 | 0 | 0 | 0 | 14 | 2 | —（handler+openapi双缺席） |
| retain50 | GET | `/v1/accounts/{principal}/usage` | retain仍在用 | 0 | 0 | 1 | 25 | 3 | src/gateway/owner_data.py:637 |
| retain50 | GET | `/v1/auth/config` | 已删核销 | 0 | 0 | 3 | 8 | 19 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/auth/device` | retain仍在用 | 0 | 0 | 3 | 2 | 14 | src/gateway/device_sessions.py:212 |
| retain50 | GET | `/v1/auth/idle-lock` | retain仍在用 | 0 | 0 | 0 | 0 | 6 | src/gateway/idle_lock.py:401 |
| retain50 | PUT | `/v1/auth/idle-lock/settings` | retain仍在用 | 0 | 0 | 0 | 0 | 6 | src/gateway/idle_lock.py:500 |
| retain50 | POST | `/v1/auth/local-session` | retain仍在用 | 1 | 0 | 8 | 29 | 12 | src/gateway/auth.py:1684 |
| retain50 | POST | `/v1/auth/lock` | retain仍在用 | 0 | 0 | 1 | 1 | 4 | src/gateway/idle_lock.py:419 |
| retain50 | POST | `/v1/auth/login` | 已删核销 | 0 | 0 | 6 | 85 | 14 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/auth/logout` | retain仍在用 | 0 | 0 | 4 | 9 | 28 | src/gateway/auth.py:1808 |
| retain50 | GET | `/v1/auth/me` | retain仍在用 | 0 | 0 | 1 | 38 | 40 | src/gateway/auth.py:1735 |
| retain50 | POST | `/v1/auth/refresh` | retain仍在用 | 0 | 0 | 0 | 3 | 1 | src/gateway/auth.py:1769 |
| retain50 | POST | `/v1/auth/unlock` | retain仍在用 | 0 | 0 | 0 | 0 | 6 | src/gateway/idle_lock.py:453 |
| retain50 | GET | `/v1/selfmod/proposals` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:192 |
| retain50 | POST | `/v1/selfmod/proposals` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:205 |
| retain50 | POST | `/v1/slack/events` | 已删核销 | 0 | 0 | 0 | 0 | 2 | —（handler+openapi双缺席） |
| retain50 | POST | `/v1/slack/interactive` | 已删核销 | 0 | 0 | 0 | 0 | 2 | —（handler+openapi双缺席） |
| selfmod6转retain | GET | `/v1/selfmod/proposals/{proposal_id}` | retain仍在用 | 6 | 0 | 0 | 0 | 3 | src/gateway/selfmod.py:244 |
| selfmod6转retain | POST | `/v1/selfmod/proposals/{proposal_id}/confirm-promote` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:303 |
| selfmod6转retain | POST | `/v1/selfmod/proposals/{proposal_id}/confirm-test` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:264 |
| selfmod6转retain | POST | `/v1/selfmod/proposals/{proposal_id}/finalize` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:319 |
| selfmod6转retain | POST | `/v1/selfmod/proposals/{proposal_id}/rollback` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:345 |
| selfmod6转retain | POST | `/v1/selfmod/proposals/{proposal_id}/run-on-copy` | retain仍在用 | 1 | 0 | 0 | 0 | 1 | src/gateway/selfmod.py:280 |

## 备注与证据

- 零引用候选 1：GET /v1/a3s/usage/cap-policy（a3s.py:1394，返回常量
  CAP_POLICY，无鉴权上下文）。真实调用方全零；*测试列 1 为
  tests/test_api196_retain50_recheck.py 守卫断言其在位（非调用方，
  2026-12-25 后端残留 A 片 90b4cc677 复核订正），余仅生成客户端与
  历史文档提及。只登记，删除须另走加速门+Hughes 批准。
- 已删核销 16 的残留引用以 404 负测与 stale 脚本为主：slack 两面
  （test_slack_mount_s3 钉 404）、a2b/delegate（test_h2 钉 404，UI2 已迁
  /v1/team/delegate）、a2a usage 三面（five9/five20 钉 404）、auth/login
  （test_gateway_auth 钉 404）、accounts 注册/激活/自助注册/成员状态等
  （零账号退役，acceptance 脚本与 auth_fixture 注释残留）。后端残留登记：
  rate_limiter 默认保护路径含 /v1/auth/login、desktop native_window
  login/self-register 钩子分支——后者连凭证 remember_login 链，按凭证
  删除门不动，只登记。
- 仅测试引用、无生产调用方的存续面：auth/idle-lock GET/PUT、auth/unlock
  （本机锁能力保留，test_idle_lock 真调用）、auth/refresh（脚本+stale
  w5 mjs 测试，UI2 无调用）、selfmod proposals POST（UI2 只读列表与
  详情/动作链，创建无 UI2 调用方）。均不满足字面零引用，维持 retain，
  供下轮观察参考。
- owner 新面等价：accounts backup/export、backup/import、delete-my-data、
  export/all、recovery/local 已双挂 /v1/owner/* 同一 handler，旧名保留至
  界面 Adapter 切换（owner_data.py 头注）；{principal} 与
  {principal}/usage 无 owner 等价面（owner/usage 只查自己）。
- 本批后端迁移（不抢界面）：load_shed 降载表补 owner backup
  export/import 与旧面等价；api_usage 观察前缀撤已删净的 a2b/slack 两组
  （同 commerce/fleet/selfmod 先例）。acceptance legacy 脚本对旧面/已删面
  的引用整体 stale，不逐行迁，登记如上。
- 未验：运行时 api_usage 计数（观察实态以网关 DB 为准，本批未查）；
  外部调用方（插件/自动化/桌面外）不在代码引用内。
