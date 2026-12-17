# JARVIS 2.0 · 35页迁移核销表（pages35 推进轮）

- 日期：2026-12-16；基线 integration/jarvis-2.0 `012ab4e3`（含 pages35b 合并 34477cdf、mascot13、cross-device2）；分支 `feature/pages35c`（worktree `~/workspace/recovery/YHD-pages35c`，未合并）；pages35d 收尾轮基线 `b0286582`、分支 `feature/pages35d`（worktree `~/workspace/recovery/YHD-pages35d`，未合并）。
- 依据：MASTER-INDEX、V1-TO-V2-MIGRATION-MATRIX、programme/04-原有页面逐页核销（35 routes / 39 page files）。
- 2.0 新家实盘：`ui2-workbench/index.html` 9 views（chat/org/space/usage/settings/skills/tools/apps/models，桌面+手机双渲染）+ `adapter.js` 单接缝（页面零后端路径）。旧 35 页仍在 `console-src/`，本轮未删任何旧入口代码、未删任何 API（196 候选 API 只观察）。
- 状态口径：**已有**=核心操作在 2.0 可用（残余操作列「待补」）；**待接**=无入口或仅本地/部分数据，核心操作未通；**已退役**=零账号定版冲突，2.0 不设入口，后端/API/数据保留待 Hughes 裁定。

## 计数对账（35 路由）

| 状态 | 数 | 路由 |
|---|---|---|
| 已有（核心已迁） | 32 | workbench, approvals, routines*, usage, verification*, inbox*, settings, governance*, Butler, Computers, ModelManager, MyEmployees, Notifications*, Office, Reminders*, TasksAudit, CapabilityCenter**, Memory**, Knowledge**, Files**, About**, SystemDiagnostics**, connections***, ops***, Allowlist***, Backup***, SharedThreads***, Support***, MyData***, Operations***, Overview***, SelfModReview***（*pages35，**pages35b，***pages35c 补接） |
| 待接 | 0 | （35 路由中无待接；残余操作见逐页「待补」列） |
| 已退役（2026-12-17） | 3 | Members, MembersPermissions, MyAccountSecurity（前端页+专属后端已删） |
| 合计 | 35 | 32+0+3=35（历史口径）；退役后 registry.ts 实测 32 条、pages/*.tsx 36 文件 |

## 逐页核销（35 路由）

| # | 路由 | 2.0 新家 | 状态 | 证据（adapter/index 实盘） | 待补精确项（API 已在后端，只差接线/UI） |
|---|---|---|---|---|---|
| 1 | workbench 工作台 | chat 三区本体 | 已有 | bots CRUD/归档、chat/stream、history、files/upload、审批卡、电脑右栏 | groups 拖拽排序、chat presave/retract、voice transcribe/speak、sessions/search、a2b/delegate、打印/翻译等低频项 |
| 2 | approvals 审批中心 | chat 审批卡+员工审批策略 | 已有 | /api/v2/approval-requests 列表/批准/拒绝、approval-policy | 旧 approvals-center rules 新建/撤销、apply-rules、批量批准/拒绝、委托、summary 徽标 |
| 3 | routines 例行程序 | 设置小卡（查看）+adapter 全套 | 已有* | 本轮 list/summary/create/update/enable/disable/run/skip-next/delete/runs/pause-all 接 /v1/routines*；设置页真列表 | 新建/编辑表单 UI、share/import-share、calendar/events 月历、scheduler/jobs 失败列表 |
| 4 | usage 用量与成本 | usage view | 已有 | /v1/usage/summary 按模型/员工真数据 | usage/report、by-task、a2a/usage/caps 上限设置、CSV/JSON 导出、balance-alerts |
| 5 | verification 验证交付 | 设置小卡（run_id 查看）+adapter | 已有* | 本轮 checklist/check 接 /v1/verification/*；小卡按 run_id 显示通过/待确认/失败数 | 逐条打勾 UI（adapter checkVerificationItem 已备）、任务详情内嵌段 |
| 6 | inbox 收件箱 | 设置小卡（未读汇总）+adapter | 已有* | 本轮 list/summary/markRead 接 /v1/inbox/*，与通知合并 | 消息列表 UI、channel/source 筛选、分页、sync/gmail 入口 |
| 7 | settings 设置 | settings view（通用/Bot/权限/保险库四 tab） | 已有 | 主题/语言/通知偏好本机、审计日志真读、数据导出本机 JSON | system/settings、a2a/settings、voice/wake、network/research 开关、upgrade check、lan/remote-access 状态、idle-lock |
| 8 | connections 连接中心 | apps view + 设置小卡（服务真列表）+adapter 全套 | 已有*** | pages35c detail/oauth-start/revoke/visible-bots/wordpress/notion/slack connect 接 /v1/connection-center*；列表+MCP 已有 | token 表单 UI、OAuth 跳转回跳 UI、详情 UI |
| 9 | ops 操作台 | chat 右栏 + 设置小卡（四数字）+adapter 全套 | 已有*** | pages35c layer0/fleet/inbox/unit-cost/routing/balance-alerts/ledger-drilldown/daily-summary/token-efficiency/lock/unlock/control/employees budget 接 /v1/ops*；观察/接管/回放已有 | ledger export 下载面（CSV/JSON 文件）、锁密码表单 UI、预算编辑 UI |
| 10 | governance 治理面 | 设置小卡（状态查看）+adapter 全套 | 已有* | 本轮 status/pause/resume/emergency-stop/clear/claims/tool-whitelist grant/revoke 接 /v1/governance/*（后端 owner 门） | 急停/暂停确认流程 UI（小卡故意不触发）、工具名单编辑 UI、认领列表 UI |
| 11 | About 关于与隐私 | 设置小卡（版本查看）+adapter | 已有** | pages35b aboutInfo/networkEgress 接 /v1/about、/v1/network/egress | 许可证全文点开 UI、出站清单人话段 UI |
| 12 | Allowlist 主机命令白名单 | 设置小卡（允许项真列表）+adapter 全套 | 已有*** | pages35c list/versions/add/replace/delete/rollback 接 /v1/owner/host-command/allowlist*（owner 门+confirm 后端校验） | 新增/回滚确认勾选表单 UI |
| 13 | Backup 备份与恢复 | 设置小卡（后端备份真状态）+adapter 全套 | 已有*** | pages35c status/list/run-now/restore-latest/accounts backup export 接 /v1/a2a/backup*、/v1/accounts/backup/export；本机 JSON 导出保留 | 立即备份/恢复确认 UI、迁移包口令表单 UI（Bundle 口径） |
| 14 | Butler 管家 | chat 首页（消页合并） | 已有 | 员工/待审批在 chat 可见 | goals/projects 概览卡（/v1/goals、/v1/projects） |
| 15 | CapabilityCenter 能力中心 | 设置小卡（技能真列表）+adapter 全套 | 已有** | pages35b listSkills/library/bindings/setSkillEnabled/bind/unbind/audit/listPlugins 接 /v1/skills*、/v1/plugins；小卡真列表（不再只靠本地目录） | 启停风险确认表单 UI、import/install 表单、rating/test、技能详情 UI |
| 16 | Files 文件 | 设置小卡（根目录真列表）+adapter | 已有** | pages35b listFiles/searchFiles/searchAllFiles 接 /v1/files*；上传已有 | 目录浏览/面包屑 UI、搜索结果 UI、重命名/删除确认 UI |
| 17 | Computers 电脑 | chat 右栏电脑面板 | 已有 | desktop-control sessions/screen/browser navigate/close/status | 按键/键入/鼠标 actions UI、sessions/{id}/audit、lan-access/devices、未接入占位删除或标注 |
| 18 | Knowledge 知识中心 | 设置小卡（状态+文档真列表）+adapter | 已有** | pages35b status/documents/search/delete/enterprise status/documents/expiring 接 /v1/knowledge* | 上传/异步任务 UI、检索结果 UI、reindex、分类管理 UI |
| 19 | Members 成员 | 无入口（零账号定版） | 已退役 | 2.0 无账号/注册/登录墙；员工走 workbench bots | 专属后端已删（GET /v1/accounts、/roles）；共用身份底座保留 |
| 20 | MembersPermissions 成员与权限 | 员工级权限中心（替代面） | 已退役 | per-employee permission-profile/grant-all/revoke-all 已有 | 专属后端已删（PATCH accounts/{principal}/permissions）；owner 权限面保留 |
| 21 | SharedThreads 共享话题 | 设置小卡（话题真列表）+adapter 全套 | 已有*** | pages35c list/detail/create/message/handoff 接 /v1/threads/shared*、/v1/threads/{id}/* | 话题详情/发言/交接 UI |
| 22 | Support 反馈与支持 | 设置小卡（工单真列表）+adapter 全套 | 已有*** | pages35c feedback/tickets create/list/detail/status/close 接 /v1/support* | 反馈表单 UI；与 E6 本机反馈合并口径 |
| 23 | Memory 记忆 | 设置小卡（条目真列表）+adapter 全套 | 已有** | pages35b entries/search/layers/decisions/export/delete 接 /v1/memory* | 搜索/遗忘确认 UI、导出下载 UI、bots/{id}/memory 列表 UI |
| 24 | ModelManager 模型管理 | models view（Model Hub） | 已有 | providers CRUD/key/test/discover、models、global-default、员工 binding/resolve、订阅 OAuth | 旧 models/presets/local/auto-pick 试算口径与 Model Hub 对齐核销 |
| 25 | MyAccountSecurity 我的账号与安全 | 无入口（零账号定版） | 已退役 | 无密码/TOTP/退出登录面 | 专属后端已删（password、totp 管理端点）；auth/me、logout、totp 登录校验共用保留 |
| 26 | MyData 我的数据 | 设置小卡（用量规则真查看）+adapter | 已有*** | pages35c a3m/me/export、usage-policy、chat/export、delete-my-data 预览(dry_run)+确认两段接既有路由；本机删除/导出保留 | accounts/export/all ZIP 下载面、删除两段确认 UI（高危） |
| 27 | MyEmployees 我的员工 | 左联系人栏+org（消页合并） | 已有 | 一句话创建/归档/恢复/删除、吉祥物家族头像 | employees/capabilities 能力倾倒口径核销 |
| 28 | Notifications 通知中心 | 设置小卡+adapter（与 inbox 合并） | 已有* | 本轮 list/ack/ack-all/delete 接 /v1/a2a/notifications*；通知偏好本机开关已有 | 通知列表 UI、免打扰/声音/浏览器通知、导出记录 |
| 29 | Office 办公室 | org view（消页合并） | 已有 | 真实员工数据组织图、点员工进聊天 | team/members/tasks、policy/approvals/pending 概览口径 |
| 30 | Operations 运行概况 | 设置小卡（汇总+告警真数据）+adapter | 已有*** | pages35c dashboard summary/analytics、metrics、alerts、alerts/rules、ready 接既有路由 | 指标图表 UI；与 Overview/ops 合并统一口径 |
| 31 | Overview 总览 | 设置小卡（名册真数据）+adapter | 已有*** | pages35c dashboard activity/roster、policy/approvals/pending、production/preflight 接既有路由 | 首页概览卡统一 UI |
| 32 | Reminders 提醒 | 设置小卡（查看）+adapter 全套 | 已有* | 本轮 list/pending/create/update/delete 接 /v1/reminders*；设置页真列表 | 新建表单 UI（标题+时间/自然语言）、deliveries ack/close、时区换算显示 |
| 33 | SelfModReview 自改审查 | 设置小卡（提案真列表）+adapter 全套 | 已有*** | pages35c proposals list/detail + confirm-test/run-on-copy/confirm-promote/finalize/rollback 接 /v1/selfmod*（批准链后端已确认存在） | diff 查看 UI、批准/回滚确认 UI |
| 34 | SystemDiagnostics 系统状态 | 设置小卡（宿主健康真测量）+adapter | 已有** | pages35b systemHealth/identitySummary/principals/permissions 接 /v1/system/health、/v1/identity*；审计日志已有 | 身份清单 UI、死亡报告、HealthBar 常驻条 |
| 35 | TasksAudit 活动日志 | chat 任务台账+settings 审计 | 已有 | tasks 列表/详情/取消、audit/events | tasks/{id}/retry、batch、导出 CSV/JSON、日历/筛选、audit/summary |

## 非路由页面文件（4）

| 文件 | 2.0 新家 | 状态 | 待补 |
|---|---|---|---|
| E6Settings.tsx | settings 通用第四小卡「设置聚合」+ 通用/Bot tab | 已有****（本机口径） | 通知级别/免打扰/声音/日期格式/字体/快捷键/反馈本机记录无后端契约（旧页即 localStorage），明示仅本机不编造同步；版本走 aboutInfo 真查看，反馈提交走已接 submitFeedback 后端工单；账号段属零账号3页定版不设入口 |
| VaultSection.tsx | settings 通用第四小卡（后端保险库只读）+ 保险库 tab 本机条目 | 已有**** | pages35d adapter 11 导出接 /v1/vault status/lock/unlock/generate-password/strength/export(掩码)/entries CRUD（owner 门、锁定 423）；小卡只显锁定态+掩码标签，完整凭据不在小卡取回，锁/解锁/增删/生成不在小卡触发；条目表单 UI 待补 |
| TimezoneForm.tsx | settings 通用第四小卡（后端真查看）+ Bot tab 时区选择（本机） | 已有**** | pages35d accountSettings/updateAccountSettings/saveTimezone 接 GET/PUT /v1/a2a/settings（时区/语言/摘要/成本路由，乐观锁 409 透传）；小卡真查看，本机选择尚未自动同步后端（明示），自动同步接线待补 |
| TasksAudit.tsx（孤儿） | 活动日志/审计段 | 已退役 | audit/export、audit/verify 补入口；孤儿文件删除须批准，本轮不删 |

## 全局组件（9）

| 组件 | 状态 | 说明 |
|---|---|---|
| GlobalSearch | 已有**** | pages35d searchBots/searchSessions/globalSearch 四源聚合（员工/会话/文件/记忆，单源失败明示进 errors 不冒充无结果）+ 设置小卡搜索行；页面注册表/历史/收藏/快捷键为本机，完整搜索面板 UI 待补 |
| MobileNav | 已有 | 手机独立布局/底栏按 2.0 视图重排 |
| LiveComputer | 已有 | 右栏电脑面板 observe/screen |
| SharedThread | 已有***（adapter） | pages35c 共享话题 adapter 全套已接；组件级详情/发言 UI 待补 |
| BotModelPicker | 已有 | 员工模型绑定进 Model Hub |
| HealthBar | 已有**** | pages35d healthBar 接 system/health 七字段（-1 哨兵映射 null 绝不当真值）+ 设置小卡手动查看；常驻 30 秒轮询健康条待补 |
| UsageFigure | 已有 | usage summary 数字 |
| DesktopDownloadLink | 已有**** | pages35d desktopDownloadLink 外链常量（无后端契约，与旧组件写死地址一致）+ 设置小卡下载行；桌面壳/手机端 CSS 隐藏分流待补 |
| IdleLock（孤儿） | 已退役 | 零账号口径下去留待裁定；auth idle-lock 后端保留 |

## 本轮补接证据

- adapter 新增 33 个导出函数（例行 10 / 提醒 5 / 收件箱+通知 7 / 治理 9 / 验证 2，含 needId 校验），全部走既有后端路由，零后端改动、零 API 删除。
- index.html 设置通用 tab 新增小卡「例行 · 提醒 · 收件箱 · 治理 · 验证」：五项真后端只读查看（例行/提醒真列表、收件箱未读汇总、治理状态、run_id 验证清单计数），原型模式明示未连接、失败明示错误，不摆假数据；急停/新建表单不在小卡冒充完成。
- 单测 `tests/test_pages35_migration.py` 4 项全过：35 路由/39 文件计数、33 导出在位、小卡标签+页面零后端路径、Node mock fetch 实跑 18 条调用路径/方法/编码/空 ID 校验。
- 既有失败（非本轮引入）：`test_botconsole2_h3.py` 2 项在基线 e0fb112a 即失败（index 无「归属公司」等标签，integration 与 pages35 两处 grep 均为 0），本轮未改该区域。

## pages35b 补接证据

- adapter 新增 33 个导出（能力 11 / 记忆 6 / 知识 7 / 文件 3 / 关于 2 / 系统状态 4），全部走既有后端路由，零后端改动、零 API 删除、旧入口保留。
- index.html 设置通用 tab 新增第二小卡「能力 · 记忆 · 知识 · 文件 · 关于 · 系统状态」：六项真后端只读查看，原型明示未连接、失败明示；启停/绑定/遗忘/删除/导出只接 adapter，不在小卡冒充表单/确认完成。
- 计数更新：已有 22 / 待接 10 / 已退役 3 = 35。

## pages35c 补接证据

- adapter 新增 68 个导出（连接 7 / 操作台 17 / 白名单 6 / 备份 5 / 共享话题 5 / 支持 6 / 我的数据 5 / 运行概况 6 / 总览 4 / 自改审查 7），全部走既有后端路由（connection_center/ops_console/host_command_allowlist/a2a backup/shared_threads/support_api/data_portability+account_erasure/dashboard+observability+health/roster/selfmod 源码实查），零后端改动、零 API 删除、旧入口保留。
- index.html 设置通用 tab 新增第三小卡「连接 · 操作台 · 白名单 · 备份 · 共享话题 · 支持 · 我的数据 · 运行概况 · 总览 · 自改审查」：十项真后端只读查看，原型明示未连接、失败明示；撤销/恢复/删除/批准/白名单写入只接 adapter，不在小卡冒充表单/确认完成。页面零 /v1/ 路径（grep=0）。
- 诚实未接通：ZIP/CSV 下载面（accounts/export/all、ops/ledger/export，adapter request 只解析 JSON）未硬接；各页表单/确认/diff/图表 UI 未做（adapter 已备）；未连真实后端实跑（mock fetch 契约测试），真机/真后端联调待合并后。
- 计数更新：已有 32 / 待接 0 / 已退役 3 = 35。35 路由补接完成，余 3 页为零账号定版冲突、待 Hughes 裁定。

## pages35d 收尾证据

- adapter 新增 19 个导出（保险库 11 / 账号设置与时区 3 / 全局搜索 3 / 健康条 1 / 桌面下载 1），全部走既有后端路由（vault/a2a settings/workbench bots/sessions+files+memory search/system health 源码实查），零后端改动、零 API 删除、旧入口保留、吉祥物 14 款未动。
- index.html 设置通用 tab 新增第四小卡「保险库 · 时区 · 全局搜索 · 主机健康 · 桌面版 · 设置聚合」：六行只读真查看，原型明示未连接、失败明示；保险库只显锁定态与掩码标签，完整凭据不在小卡取回，锁/解锁/增删/生成密码只接 adapter 不在小卡触发。页面零 /v1/ 路径（grep=0）。
- 诚实未接通：E6 本机偏好（通知级别/免打扰/声音/日期格式/字体/快捷键/反馈本机记录）无后端契约、明示仅本机；时区本机选择尚未自动同步后端；全局搜索历史/收藏/快捷键/完整面板、HealthBar 常驻轮询条、DesktopDownloadLink 桌面壳/手机端隐藏分流、保险库条目表单 UI 未做；未连真实后端实跑（mock fetch 契约测试），真机/真后端联调待合并后。
- 计数不变：已有 32 / 待接 0 / 已退役 3 = 35；非路由件与全局组件待接清零（残余 UI 见各行待补）。

## 零账号3页退役（Hughes 2026-12-17 批准）

- Members、MembersPermissions、MyAccountSecurity：Hughes 问「前端都没有，后端留着做什么」，批准「查清没人用的后端就删掉」。逐接口查调用方后：旧控制台三页文件、registry 入口、Settings/E6/Workbench 链接已删。
- **专属后端已删**：GET /v1/accounts、GET /v1/accounts/roles、PATCH /v1/accounts/{principal}/permissions、POST /v1/accounts/{principal}/password、/v1/accounts/totp/* 管理端点（status/setup/confirm/cancel/disable/admin-reset/backup-codes）。
- **共用身份底座保留**：auth login/local-session/me/refresh/logout/config、totp 登录第二因子校验与恢复钩子、accounts register/activate/self-register/recovery/backup、export/delete-my-data、POST /v1/accounts 建号（隔离测试与底座 provisioning）、owner 权限面。数据文件未删，git 标签 pre-zeroaccount-retire-20261217 可回滚。

## pages35e 可操作证据（只读/半接→真写动作）

- 盘点：adapter 导出 246、index 已用 99、未用 147；pages35/b/c/d 写接口几乎全未在页面触发，四张小卡全只读。本轮设置通用新增第五卡「可操作」（桌面+手机共用 settingsHTML），32 个写/搜索操作在页面真触发，全部经 adapter 单接缝，index 零 /v1/ 路径，零后端改动、零 API 删除。
- 已做成真操作：提醒一句话新建/删除确认；例行启停/手动跑确认/跳过下次/删除确认/全部暂停-恢复确认；通知确认/全部确认/删除确认；收件箱标已读；反馈提交成工单/工单关闭确认；立即备份确认/恢复最近备份双确认；时区显式同步到后端；治理全局暂停/恢复确认、紧急停止双确认/解除确认；技能启停（高危/风险未知启用确认并复述 acknowledge_risk）；记忆/知识/文件三源搜索（单源失败明示）+记忆遗忘/知识删除确认；共享话题新建/以参与者发言；后端保险库锁定确认；已连接服务撤销确认。危险动作二次确认，失败诚实报错不假成功，原型模式明示未连接不执行。
- 实测：tests/test_pages35_migration.py 16/16（新增可操作接线+Node 行为 harness：原型不执行/取消确认不调用/确认删除真调用/高危技能确认体/急停双确认/恢复失败诚实报错）；headless 隔离数据目录真网关桌面 1440+手机 390 实点：提醒新建→列表 1→删除确认→0、反馈成工单、时区同步、全部确认、立即备份、治理暂停（paused_all=true）→恢复、保险库锁定因隔离环境无 secret backend 诚实 503 失败、三源搜索；原型桌面/手机明示未连接。零 JS 异常（live 仅保险库 503 资源日志）。既有失败 test_ui2_roster_dual_render 1 项在基线 integration 同样失败，非本轮引入。
- 剩余只读/未做（明示不造假）：例行新建/编辑表单、连接 OAuth/token 表单与可见员工、共享话题交接、技能绑定/导入、白名单新增/替换/删除/回滚表单、ops 锁/预算编辑、自改批准链 diff/确认、我的数据删除两段 UI 与 ZIP/CSV 下载面、保险库解锁/条目增删/生成密码、验证逐条打勾、时区自动同步（现显式点击同步）、HealthBar 常驻轮询、全局搜索历史/收藏/快捷键、E6 本机偏好（无后端契约，仅本机）、桌面下载外链（无后端契约）。

## pages35f 剩余只读处置证据

- 设置通用新增第六卡「可操作二」（桌面+手机共用），pages35e 剩余清单逐项真接约 55 个操作，全部经 adapter 单接缝、index 零 /v1/ 路径、零后端改动、零 API 删除：例行新建（自然语言时间）/改名/运行记录；验证清单读取+逐条打勾；共享话题交接；技能绑定/解绑/绑定查询/文件导入（.zip/.md/.json，默认未启用）；白名单列表+版本/新增/删除/回滚（确认+审计，owner 门）；ops 锁状态/单位成本/余额告警/本周 token 真读+锁定/密码解锁/员工预算/暂停恢复控制；治理认领真读+工具授予/撤销；自改提案列表/详情/确认副本测试（confirm-test→run-on-copy 令牌内存链式不显示）/确认合入双确认（confirm-promote→finalize）/回滚双确认；我的数据 ZIP/JSON/会话/账本 CSV/记忆真下载+删除两段（dry_run 预览→打字「删除我的数据」+双确认）；迁移包口令导出下载；保险库解锁确认/条目列表（掩码）/新增登录条目/删除双确认/生成强密码（一次显示可清除）/强度评分/掩码导出；连接详情/可见员工/OAuth 发起（新窗口授权）/Notion/Slack/WordPress token 连接；工单状态设置；运行概况（活动/告警规则/待批策略/生产预检/系统指标）真读；全局搜索+历史/收藏（本机明示）；HealthBar 30 秒常驻轮询（只更新健康行不整页重渲染）；时区改选自动同步后端（失败明示，可手动重试）。
- adapter 修复与新增：deleteHostAllowlist 改后端契约 ?confirm=true 查询参数（原发 body，后端不认）；requestBlob 支持 method/body 并透传 Content-Disposition 文件名；新增 downloadMyDataZip/downloadOpsLedger/importSkill（multipart）。凭据类输入只读 DOM 可见框、用后清空，绝不进 forms/localStorage/日志；危险动作二次/双确认；失败诚实报错；原型明示未连接。
- 实测：tests/test_pages35_migration.py 18/18（新增接线+Node 行为 harness：原型不执行/例行新建契约/白名单取消不调用与 confirm 体/删除未打字与单确认不执行双确认执行/自改令牌链式且文案不含令牌/保险库密码不进 forms/验证打勾；旧断言两处按新现实更新：白名单删除路径带 ?confirm=true、vaultUnlock 已在可操作二卡触发而 getVaultEntry 仍不在页面）；index 内联 12 段 node --check 全过；adapter node --check 过。
- headless 实点（隔离 HOME/JARVIS_DATA_DIR=/tmp/p35f-*、真网关 18754、/ui2/，Playwright headless shell）：原型桌面 1440/手机 390 卡可见、点新建例行明示未连接未执行、零 JS 错误；live 桌面 1440/手机 390 例行新建后端确认入列表、白名单新增确认后入列表（手机首轮同 id 重复被后端诚实拒绝、换 id 后成功）、全局搜索四源 0/0/0/0+历史入列、删除预览 dry_run 明示未删、ZIP 真下载（jarvis-my-data-*.zip）、健康轮询文本真数值更新；确认弹窗实弹。零 JS 异常。
- 计数不变：已有 32 / 待接 0 / 已退役 3 = 35（本轮是已接页内操作深度补齐，不改变路由计数口径）。

## 下一轮优先序

1. 仍未做（明示不造假）：操作台设锁密码（防锁死，待专门流程）、保险库卡/联系人条目表单与条目编辑、例行分享/导入与月历、连接 OAuth 回跳页内完成（现新窗口授权后刷新列表）、全局搜索快捷键/完整面板、DesktopDownloadLink 客户端分流隐藏；逐页「待补」低频项（workbench 分组/语音、审批规则/批量、usage 导出/上限、settings 开关、电脑按键/鼠标等）按使用频率再排。
2. E6 本机偏好与桌面下载外链无后端契约，保持仅本机/外链明示，不编造同步。
3. 入口已移除 3 页已定版（上节），恢复/删除待 Hughes 裁定。
