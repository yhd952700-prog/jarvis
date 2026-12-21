# 五家前端逐模块比较表（2026-12-19）

依据 Hughes《五家前端成熟源码引入、替换与清理指令》。审计：jarvis-2.0-programme/AUDIT-five-frontend-modules-20261219.md、AUDIT-jarvis-chat-roster-frontend-20261219.md。
权威树裁定（本线）：ui2-clean 为唯一工作台源（网关默认入口、Hughes 三区形态）；frontend/ 为 React 组件/构建层供 islands；console-src 为旧控制台回滚面，后续退役另批；不再新增第四套。
外观：三区、左栏一行、菜单工作/组织架构/连接模型/设置、用量只在设置、底部连接应用/工具/技能、吉祥物家族、无系统 Bot。

| 模块 | 处置 | 来源（commit/许可证） | 理由/后端契约 |
|---|---|---|---|
| 聊天流式渲染 | 完整替换（本批） | OpenMausBot markdown-stream-blocks/transcript-follow a6a2b8b4 Apache-2.0；Rakazo chat-ui 形态 1cf4ae33 Apache-2.0 | 流式块切分+跟随滚动替全量 innerHTML 强滚底；POST /v1/chat/stream SSE 不变 |
| 员工列表 | 完整替换（本批） | OpenMausBot bot-panel rows/Sidebar 逻辑 a6a2b8b4 Apache-2.0 | React island 替 rosterHTML 字符串拼接；GET /v1/workbench/bots、置顶/隐藏/未读偏好保留 |
| 员工创建 | 完整替换（本批） | Rakazo create-bot-dialog 1cf4ae33 / OpenMausBot NewBotDialog a6a2b8b4 Apache-2.0 | 三项表单 island；live 接 creation-drafts 草稿→确认→落库（此前页面零调用），取消/失败 discard |
| 员工资料/编辑 | 完整替换（第二批片D） | OpenMausBot bot-panel DetailsTab/SettingsPage a6a2b8b4 Apache-2.0；Rakazo bot-settings-sections/bot-profile-patch 1cf4ae33 Apache-2.0；Paperclip AgentBudgetsPanel 76e93e69 MIT；Hermes profiles f475d8c5 MIT、OpenClaw agents/memory 66c4daa2 MIT（Solid 只学形态） | profile-island 唯一权威：资料六组+记忆精选/权限/预算 live 分区（员工自身 Space 门），编辑全字段 island；draftForm/renderAvGrid/readForm/资料页 HTML 整删；生日不可变、性格无模型不编造；enterprise/ 未碰 |
| 多员工协作 | 引入（下批） | OpenMausBot room-feed + Paperclip coordinator 76e93e69 MIT | room=Space 协作面；交接/NeedsYou 补主管层 |
| 任务 | 完整替换（第二批片A） | Paperclip task surfaces/LiveUpdates 76e93e69 MIT | task-island 替任务 HTML 字符串渲染；GET /v1/tasks、GET /v1/tasks/{id}、retry、batch cancel、goals/assign 真接，空间过滤与服务端权限不变 |
| 多员工协作 room | 完整替换（第二批片B） | OpenMausBot room-speaker/room-members/GroupView a6a2b8b4 Apache-2.0；Paperclip coordinator 交接形态 76e93e69 MIT | room-island 替共享话题 HTML 字符串面板；真接 /v1/threads/shared*（列表/建/读/发言/交接），参与者只 offer 同空间员工，可见性服务端 E11 裁定；发言人头只在换人时显示，交接事件为系统行 |
| 任务 | 提取逻辑（下批） | Paperclip issues/responsibilities/org-chart MIT | 五家唯一完整任务系统；等 Task 契约对齐 |
| 审批权限 | 引入（下批） | Paperclip Approvals/access MIT + OpenClaw standing-grant 形态 66c4daa2 MIT | 服务端裁定不变，前端只呈现；演示审批卡与真卡合并 |
| 电脑面板 | 完整替换（第二批片B） | OpenMausBot ComputerPanel/Heading a6a2b8b4 Apache-2.0；Rakazo ComputerStatus 1cf4ae33 Apache-2.0 | computer-island 为唯一右区电脑面（团队/个人切换保留）；真接 GET /v1/desktop-control/bots/{id}/computer（Rakazo 格式）+ /v1/workbench/bots/{id}/activity?space_id=（Space 门）+ 浏览器/桌面/终端/接管/急停既有 API；无会话 stopped、screenAvailable=false，不编造画面/租约 |
| 终端 | 完整替换（第三批片A） | Hermes terminal f475d8c5 MIT（逻辑提取，不搬 Electron IPC） | terminal-island：持久会话恢复（terminalState 既有单通道恢复后端活跃会话+history+待批号）、结构化 scrollback、跟随滚动、↑↓ 历史回溯、busy 防重；真接 terminal sessions/commands/close，每命令逐条审批；xterm 不引入——后端是 argv 请求/响应非 pty 流、输出已服务端去 ANSI，引入即假 pty，故无新依赖/SBOM 项；无会话/flag 关如实空态 |
| 文件成果 | 完整替换（第三批片A） | Paperclip artifacts 76e93e69 MIT + OpenMausBot file-viewers a6a2b8b4 Apache-2.0 | files-island：成果卡（来源/类型/大小，normalizeArtifacts 去重归一在 island）+ 预览窗格（文本 artifactText、图片 downloadFile blob、链接直开）；成果源为员工真实任务/详情 artifacts；无文件/未连接如实空态；重复下载通道 artifactDownloadUrl 整删，downloadFile 单通道 |
| Skills/MCP | 引入（下批） | Hermes capabilities MIT + Rakazo plugins Apache-2.0 | 目录/详情+MCP 表单 |
| 连接应用 | 提取逻辑（下批） | Paperclip features/connections MIT | 连接向导状态机带架构测试 |
| 终端 | 提取逻辑（下批） | Hermes terminal f475d8c5 MIT + xterm 直接依赖 | 持久/恢复/pty 流；不搬 Electron IPC |
| 文件成果 | 引入（下批） | Paperclip artifacts MIT + OpenMausBot file-viewers Apache-2.0 | 成果卡/预览互补 |
| Skills/MCP | 完整替换（第三批片B） | Hermes capabilities f475d8c5 MIT + Rakazo plugins 1cf4ae33 Apache-2.0 | skills-island：技能/聊天工具/MCP 目录+详情+新建/启用确认/MCP 表单+本地技能库+内置技能工具开关+待审草稿段；真接 /v1/skills、chat-tools、library、/v1/mcp/servers、草稿队列单通道；test null 无法验证、available=false 无开关、未绑 MCP 机主专用 |
| 连接应用 | 完整替换（第三批片B） | Paperclip features/connections 76e93e69 MIT 状态机 | apps-island 连接应用中心（连接模型向导为第二批 connect-island）：Grok 形态分类预览6+查看全部/两列行式/已连接计数/搜索/分类；真接 /v1/connect-apps 多账号面+loadConnections 归属；verified 才显已连接、Drive 先不连无入口、OAuth 无授权地址如实报未发起、Key 内存态一次交后端即清 |
| 模型 | 引入（下批） | Rakazo model-settings Apache-2.0 | 按角色选模+兼容端点贴 Model Hub |
| 用量 | 引入（下批） | Paperclip Costs/budgets MIT | 用量只在设置；软预算贴裁定 |
| 事件通知 | 完整替换（第二批片A） | Paperclip LiveUpdatesProvider/live-invalidation-batcher/live-query-recovery 76e93e69 MIT | live-updates.ts 单事件消费层接 JarvisAdapter.eventStream：订阅扇出、失效合并、退避重连、断线单轮询兜底、重连 resync、隐藏暂停；删旧第二 SSE 通道与审批/通知各自轮询 |
| 审批权限 | 四档 island（第二批片C） | Paperclip Approvals/access 76e93e69 MIT + OpenClaw standing-grant 形态 66c4daa2 MIT | 设置权限组四档 select 改 model-usage-island，敏感/保留恒问，服务端裁定不变；审批卡已在聊天 island |
| 电脑面板 | 引入（下批） | OpenMausBot BrowserPanel Apache-2.0 | 右区画面流+Agent 光标；禁假画面，等电脑契约同批 |
| 终端 | 完整替换（第三批片A） | Hermes terminal f475d8c5 MIT（逻辑提取，不搬 Electron IPC） | terminal-island：持久会话恢复（terminalState 既有单通道恢复后端活跃会话+history+待批号）、结构化 scrollback、跟随滚动、↑↓ 历史回溯、busy 防重；真接 terminal sessions/commands/close，每命令逐条审批；xterm 不引入——后端是 argv 请求/响应非 pty 流、输出已服务端去 ANSI，引入即假 pty，故无新依赖/SBOM 项；无会话/flag 关如实空态 |
| 文件成果 | 完整替换（第三批片A） | Paperclip artifacts 76e93e69 MIT + OpenMausBot file-viewers a6a2b8b4 Apache-2.0 | files-island：成果卡（来源/类型/大小，normalizeArtifacts 去重归一在 island）+ 预览窗格（文本 artifactText、图片 downloadFile blob、链接直开）；成果源为员工真实任务/详情 artifacts；无文件/未连接如实空态；重复下载通道 artifactDownloadUrl 整删，downloadFile 单通道 |
| Skills/MCP | 引入（下批） | Hermes capabilities MIT + Rakazo plugins Apache-2.0 | 目录/详情+MCP 表单 |
| 终端 | 提取逻辑（下批） | Hermes terminal f475d8c5 MIT + xterm 直接依赖 | 持久/恢复/pty 流；不搬 Electron IPC |
| 文件成果 | 引入（下批） | Paperclip artifacts MIT + OpenMausBot file-viewers Apache-2.0 | 成果卡/预览互补 |
| Skills/MCP | 完整替换（第三批片B，见上） | Hermes capabilities MIT + Rakazo plugins Apache-2.0 | 同上 |
| 连接模型向导 | 完整替换（第二批片C） | Paperclip ConnectionSetupFlow 76e93e69 MIT 状态机 + Rakazo use-model-connection-form 1cf4ae33 Apache-2.0 双路表单 | connect-island：订阅 OAuth/API Key 双路、发现竞态守卫、Key 内存态一次交后端加密即清；连接应用向导另批 |
| 模型 | 完整替换（第二批片C） | Rakazo model-settings 1cf4ae33 Apache-2.0 | 供应商列表/测试/发现/全局默认/归属进 connect-island，真接 model hub API |
| 用量 | 完整替换（第二批片C） | Paperclip Costs/budgets 76e93e69 MIT + OpenClaw usage 66c4daa2 MIT | model-usage-island 只在设置用量组；独立用量页删、预算弹窗改跳设置；未定价未知不按 0，软提醒不中断，硬上限只读可移除 |
| 事件通知 | 提取逻辑（下批） | Paperclip LiveUpdatesProvider MIT + OpenMausBot inbox | 单 socket 失效批处理为地基 |
| 会话 | 提取逻辑（下批） | Hermes session hooks MIT + Rakazo thread 查找/置顶 | UI 保 JARVIS 形态 |
| 桌面三区壳 | 保留+学形态 | Rakazo shell/app-rail Apache-2.0 | 三区锁定不搬整壳 |
| 手机 Companion | 保留+学形态 | Rakazo mobile 信息架构 Apache-2.0 | RN 不移植，同组件响应式 |
| 设计系统 | 保留 | JARVIS 令牌唯一源 | 不引入 Tailwind 第二色板；上游类名映射令牌 |
| frontend/ 旧组件库 | 清理（本批整删） | 自研未接后端 | 20 组件+hooks+types+utils+Tailwind 第二样式权威全删（无消费者实测）；frontend/src 只剩 workbench islands 五文件 |
| console-src 旧控制台 | 合并/退役（另批） | 自研 | 回滚面，退役须正典登记+打包同步 |

许可证：Rakazo/OpenMausBot Apache-2.0（LICENSE+NOTICE 保留，enterprise/ 禁）；Paperclip/Hermes/OpenClaw MIT 版权行保留；OpenClaw THIRD_PARTY_NOTICES 随件。第三方剔除遥测/品牌资产；mermaid/katex/pdfjs 懒加载登记 SBOM。

## 无补丁无重叠计数（Hughes 2026-12-19 重申后复核）

口径：ui2 作者源 = 全文剔除注入 bundle 标记区；bundle 为生成物，源在
frontend/src/workbench，禁手改。基线 integration 53e8c4c9 → 本批。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 949,609 | 949,281 | -328；全文 1,102,083（+React bundle 152,746） |
| rosterHTML/msgsHTML 引用 | 3/3 | 0/0 | 旧渲染函数整删 |
| emptyHTML/suggestHTML/permApprovalCardsHTML | 3/3/7 | 0/0/0 | 改结构化快照，删 HTML 字符串通道 |
| islands dangerouslySetInnerHTML | 6 | 0 | 头像/空态/审批/建议/创建头像全结构化 |
| islands 组件内 <style> | 1 | 0 | 样式并回 ui2 唯一 style，复用 avgrid/avopt/modal-foot |
| style 块 / !important | 1 / 49 | 1 / 49 | 未新增；49 条为治理线实测承重保留（见下） |
| addEventListener（作者源） | 55 | 55 | islands 新增 0（React onClick 14）；未替换模块旧监听未动 |
| document click 监听 | 2 | 2 | 治理线双分发器，未新增 |
| innerHTML（作者源） | 106 | 103 | -3；余为未替换模块 |
| data-act（作者源） | 188 | 179 | -9；island 意图走 bridge 回调 |
| MutationObserver / 重复静态 id | 0 / 0 | 0 / 0 | 181 静态 id 零重复 |
| frontend/src 文件 | 52 | 5 | 旧库整删，只剩 workbench islands |
| 全仓 diff（对基线） | — | +1,243 / -8,686 行 | 净删 7,443 行 |

唯一权威：员工列表/聊天消息/创建表单 = React islands；业务状态 =
adapter/store（islands useState 仅创建表单本地字段 5 + 跟随状态机，
不存业务数据）；头像资产 = avatarAsset() 单源（islands 取 src/alt，
旧面 avatarIMG 由它派生）；样式 = ui2 唯一 style + JARVIS 令牌；
ui2-workbench 为 sync 生成副本（md5 相等、--check 守卫），非第二权威。

保留项（实测理由 + 清除计划）：
- draftForm 编辑表单：第二批片D 已整删（见下计数），资料/编辑唯一走
  profile-island。
- avHTML/stateBadgeHTML 等 HTML 构建器：供组织图/电脑区/抽屉等未替换面；
  各面 island 化时逐个删，头像资产已单源。
- 作者源 innerHTML 103 / 监听 55 / data-act 179 / onclick 属性 21：
  未替换模块（任务/审批/电脑/连接/模型/用量/设置等）旧实现；按剩余顺序
  逐模块替换，每批计数必须下降、不得新增。
- !important 49：治理 F-03 实验实测承重（删则 336 元素状态样式漂移）；
  逐条清除须带 computed-style 快照比对，不盲删。
- console-src 旧控制台：回滚面，与 ui2 双实现并存；退役另批（正典登记+
  打包同步），退役前不新增功能。
- React bundle +152,746B：组件层地基成本；后续模块逐块删旧后作者源
  继续下降，bundle 增量须逐批报告。

## 第二批片A计数（LiveUpdates + 任务 island，基线 73d41f07）
## 第二批片C计数（连接向导 + 模型/用量/审批，基线 73d41f07）

口径同上（作者源剔除注入 bundle）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 1,008,311 | 1,006,536 | -1,775；全文 1,166,328（bundle 159,736） |
| EventSource / lsSSE / connectSSE | 3 / 42 / 4 | 0 / 0 / 0 | 旧第二 SSE 通道整删，avatarStream 单权威 |
| jarvis:event 广播 | 1 | 0 | 改 live-updates 订阅扇出 |
| setInterval（作者源） | 7 | 5 | 删审批 20s + 通知 30s 轮询；断线兜底轮询只在 live-updates 内单例 |
| addEventListener（作者源） | 61 | 59 | 删 avatar-state 监听 + lsSSE 监听 |
| data-wk-act | 29 | 24 | 任务 assign/detail/retry/cancel/demo-done 改 island bridge |
| innerHTML（作者源） | 103 | 103 | 任务面改 island 挂载点，未新增；余为未替换模块 |
| frontend/src/workbench 文件 | 5 | 7 | +live-updates.ts +task-island.tsx |

唯一权威：事件消费 = live-updates（单 eventStream 消费者，审批/任务/
空间/通知订阅刷新）；任务列表/详情 = task-island；业务状态仍
adapter/store。保留项：avatarStream 与 eventStream 为两条不同后端契约
（状态快照 vs 事件总线），非重复；health/pairSync/recTimer 三个
setInterval 与事件无关（健康探针/跨设备核对/录音计时），不在本批。
## 第二批片B（room + 电脑面板）计数

基线 73d41f07 → 本批。作者源口径同上（剔除注入 bundle 标记区）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 1,008,322 | 994,981 | -13,341；bundle 170,509B（React 地基上 +room/computer 两 island） |
| script 块 | 29 | 28 | 模块12 电脑脚本整删 |
| innerHTML（作者源） | 103 | 100 | room/电脑字符串渲染删 |
| data-act | 188 | 174 | -14，island 意图走 bridge |
| JarvisClean.onClick | 22 | 20 | 模块12 + 补材料重复监听删 |
| afterRender 钩子 | 14 | 10 | 电脑三钩子 + mascot paint 两钩子删（botconsole 任务/成果保留 2） |
| onclick 属性 | 21 | 20 | 手机电脑区内联 onclick 删 |
| addEventListener | 61 | 61 | islands 新增 0 |
| !important | 49 | 48 | 隐藏重复电脑段的 display:none 规则整删 |
| style 块 | 1 | 1 | room 样式并入唯一 style，组件内 style 0 |

删旧清单：compScopeHTML/teamCompHTML/renderComp 字符串版（含隐藏
detail/dacts）、模块12 jc-comp 全脚本、botconsole computerHTML 段
（CSS 隐藏的重复电脑面）及其浏览器/桌面/终端动作分支与重复
computerSummary/terminalState 拉取、mascot console
actsHTML/computerHTML/waitingHTML/blockedHTML/consoleHTML/
paintMascotConsole（等待/受阻改入 computer island 快照）、
jcOpenShared 等五函数 HTML 字符串版、adapter 重复
sendSharedThreadMessage/getSharedThread 重复实现（当时调用方改走
sendSharedThread/readSharedThread 单通道；第六批片C 按 pages35c
契约把单实现正名为 getSharedThread/sendSharedThreadMessage，
旧名 readSharedThread/sendSharedThread 全删，仍单通道真接
GET /v1/threads/shared/{id} 与 POST /v1/threads/{id}/message）。
保留项：botconsole 任务/活动（ops）/成果段（任务片后续 island 化，
其电脑段已删、不再与 computer island 重叠）；设置页 p35 共享话题
小卡（设置片范围，仍走同一 adapter 单通道）。
| 作者源字节 | 1,008,337 | 993,286 | -15,051；全文 1,170,184（bundle 176,868） |
| innerHTML（作者源） | 103 | 92 | -11 |
| data-act（作者源） | 188 | 170 | -18 |
| addEventListener（作者源） | 61 | 60 | -1（data-us change 监听删，click 走 JarvisClean 分发器同删） |
| style 块 / !important | 1 / 49 | 1 / 49 | 未新增 |
| islands dangerouslySetInnerHTML / 组件内 style | 0 / 0 | 0 / 0 | 新 island 同守 |
| frontend/src 文件 | 5 | 7 | +connect-island/model-usage-island |
| 独立用量页 view-usage/ph-usage | 2 | 0 | 用量只在设置，预算弹窗改跳设置用量组 |

删除旧实现：mhPanelHTML/subConnect/toggleCustomSub/addCustomSub/pickModel/
mhKeyPresent/_mhCache/apprTierSelectHTML/setUsageChart 图表/data-us-* 监听/
liveOAuthNoticeHTML/liveOidcFill/JarvisBudget.optionsHTML/用量 money() 与
controls/softCard/rows/line/body HTML 构建器。唯一权威：连接向导表单与
状态机 = connect-island（业务状态仍 providers/adapter）；用量渲染与金额 =
model-usage-island（数据仍 usage 模块 st + JarvisFormat 格式化）；审批四档
呈现 = model-usage-island（档位状态仍 apprTierSt/后端）。Key 只在 island
内存态，一次性交后端加密存储后即清，不入前端存储/日志/回显。
## 第二批片D 员工资料 island 计数（基线 73d41f07 → 本批）

口径同上（作者源剔除注入 bundle 标记区）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 1,008,311 | 978,719 | -29,592 |
| 全文 / bundle 区 | 1,161,578 / 153,267 | 1,163,568 / 184,849 | profile island +31,582 bundle，作者源净删覆盖大半 |
| draftForm 引用（双入口+islands 源码） | 2 | 0 | 定义+调用整删，grep 归零 |
| renderAvGrid/readForm/confirmCreate/liveCreate/advGroupsHTML/jcChiefPreset | 各 ≥1 | 0 | 旧编辑/资料 HTML 字符串与死创建路径整删 |
| innerHTML（作者源） | 103 | 100 | -3 |
| addEventListener（作者源） | 61 | 60 | -1（高级组 toggle 监听随 island 受控 details 删） |
| data-act（作者源） | 188 | 173 | -15 |
| script 块 | 29 | 28 | 员工资料页 IIFE 整删 |
| style 块 / !important | 1 / 49 | 1 / 49 | 未新增；island 无组件内 style、dangerouslySetInnerHTML 0 |
| frontend/src 文件 | 5 | 6 | 新增 profile-island.tsx 唯一资料/编辑权威 |

真接：保存走 updateEmployee（expectedUpdatedAt 冲突不覆盖）+ permApplyForm
（权限/审批后端写入，失败明示）；记忆精选 curated-memory 增删、权限
getPermissionProfile/getApprovalPolicy（permSyncEmployee 单源）、预算
employeeBudget 只读分区，均按员工自身 spaceId 读取（profileSpaceGate：
已归属但 spaceId 未解析即阻断，禁借筛选空间跨空间取数）；原型模式明示
未接后端、不显示假精选。外观保 modal/set-card/bc-dgroup/avgrid/adv-sub
既有类与吉祥物家族；生日只读不可变，性格无真值只显示「接通模型后由它
自己讲述」，随机性格生成器 chooseOwnPersonality 已删。

## 第三批片A（终端 + 文件成果 island，基线 982f8fef）
## 第三批片B Skills/MCP + 连接应用 island 计数（基线 982f8fef → 本批）

口径同上（作者源剔除注入 bundle 标记区）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 948,521 | 948,166 | -355；删 resultsHTML/artifactsOf/art-* 分支/termOut 字符串/artifactDownloadUrl/frameFromBlob/mount 双份插入/activityHTML 重复活动面，新增会话恢复+结构化条目+files bridge 宿主代码；全文 1,170,815（bundle 222,649，+5,638 两 island） |
| innerHTML（作者源） | 86 | 85 | botconsole mount 双份 tmp.innerHTML 合一 |
| data-act（作者源） | 141 | 140 | showModal 关闭钮改 DOM 创建，删 data-act 字符串通道 |
| addEventListener（作者源） | 57 | 57 | islands 新增 0（React onClick/onScroll/onKeyDown） |
| style 块 / !important | 1 / 48 | 1 / 48 | 未新增；island 组件内 style 0、dangerouslySetInnerHTML 0 |
| frontend/src/workbench 文件 | 12 | 14 | +terminal-island.tsx +files-island.tsx |

删旧清单：resultsHTML 字符串渲染、artifactsOf 宿主归一（移入
files-island normalizeArtifacts）、data-bc art-view/art-dl/open 三分支
（改 island bridge）、termOut 单字符串覆盖式输出（改结构化条目
scrollback）、terminalSession/terminalApproval/terminalOut 快照字段、
adapter 重复下载通道 artifactDownloadUrl（函数+导出，downloadFile
单通道）、botconsole 死函数 frameFromBlob、mount 桌面/手机双份插入、
activityHTML 重复活动面（活动唯一面 = computer island activityRows，
执行日志 replay 入口保留在操作台头）。
唯一权威：终端面 = terminal-island（嵌 computer island 右区，业务
状态仍 compCache + adapter terminal 单通道，恢复走既有 terminalState）；
成果面 = files-island（状态仍 botconsole cache + listBotTasks/
getTaskDetail/artifactText/downloadFile 单通道）。
保留项：botconsole 任务/操作台头字符串段（任务面后续 island 化，
其成果/活动段已删、不再与 files/computer island 重叠）；设置页文件区
（文件管理面，非成果面，另批）；空间 outputs 本地演示串（room 面）；
xterm 不引入理由见上表（无 pty 契约）。
验证：npm ci + build:islands canonical（vite 214,537B 注入）、
typecheck 干净、sync 双入口 md5 dbf7b711 相等；pytest
test_frontend_five_islands + test_botconsole_h1 20 过（botconsole
旧标记断言基线即败，本批按 island 契约更新不降强度）；
Playwright 桌面1440/手机390 创建→右区/成果空态 + 双 island
结构化快照 harness 实拍零 pageerror，截图
shots-frontend-five3-20261219/（verify_terminal_files.py）。
双引擎口径（Hughes 2026-12-19 改裁）：Node sidecar 为运行时引擎，
前端仍 React islands 唯一组件权威、adapter/store 业务状态唯一、
eventStream 单事件层；终端 island 只接既有 adapter 单通道契约
（terminalState/terminalStart/terminalCommand/terminalClose →
/v1/desktop-control/bots/{id}/terminal*），sidecar 若承接终端通道
须在该契约点之后替换实现，前端不另建第二终端后端/状态/渲染权威。
| 作者源字节 | 948,521 | 926,708 | -21,813；全文 1,172,124（bundle 245,416，+28,405） |
| innerHTML（作者源） | 86 | 83 | -3（清另一端/清 modal 保留） |
| data-act（作者源） | 141 | 132 | -9（技能/工具卡 data-act 整删） |
| addEventListener（作者源） | 57 | 54 | -3（apps input/change + skills input 监听删） |
| data-sk-act / data-apps-act / data-apps-tab / data-apps-cat | ≥1 | 0 | 旧分发属性全删，意图走 bridge |
| style 块 / !important | 1 / 48 | 1 / 48 | 未新增；新 island 组件内 style 0、dangerouslySetInnerHTML 0 |
| frontend/src/workbench 文件 | 12 | 14 | +skills-island.tsx +apps-island.tsx |

删旧清单：skillHTML/skillsHTML/toolHTML/toolsHTML/serverHTML/mcpHTML/
acctHTML/rowHTML/secHTML/html() 两模块字符串渲染、两模块 modal HTML
字符串（添加/Key/详情授权/撤销/应用详情/新建技能/启用确认/MCP 添加删除）、
JarvisClean.onClick 两分发器（data-sk-act/data-apps-*）、document input×2
+ change×1 监听、builtinSkillsHTML/builtinToolsHTML/jcSwitch、
draftSectionHTML/draftPreviewHTML、esc/jsArg（两模块内）、
[data-apps-tab]/[data-apps-cat] 死 CSS 选择器。
唯一权威：技能/工具/MCP/草稿/内置渲染 = skills-island；连接应用目录/
账号/异常/弹窗 = apps-island；业务状态仍 adapter/store（st/liveDrafts/
localStorage 内置开关），islands 只持表单/搜索/选择本地态；图标资产
APP_ICONS/TOOLS 单源，宿主 jcIconNodes 结构化解析、island 渲染 SVG
节点（无 HTML 字符串通道）。保留项：APPS/APP_ICONS/BUILTIN_SKILLS/
TOOLS 目录数据（96 应用目录真源，非渲染）；ownPickHTML/ownBadgeHTML
供设置/保险库等未替换面（apps 行归属改结构化快照）；jcAppsPop 底部
连接应用/工具/技能入口（形态保留，非本片渲染面）；图标底色统一
jc-apps-ico 令牌（旧内联 style 逐应用底色随组件内 style 0 退役）。
验证：npm ci + build:islands canonical（vite 234,985B 注入）、
typecheck 干净、sync 双入口 md5 相等；pytest islands+draft+dual-render
相关 16 过；Playwright 桌面1440/手机390 连接应用/技能/工具零
pageerror，截图 shots-frontend-five3-20261219/（desktop1440-*/
mobile390-* + verify_skills_apps.py）。已知既败（非本批）：
test_ui2_roster_dual_render 模型页 2 项（_mhCache 第二批已删）、
test_accept2_toast_cards toast/电脑区 3 项，基线即败。
## 第三批片C（会话历史 + 通知面板 + 移动 Companion，基线 982f8fef）

处置更新：会话「提取逻辑（下批）」→完整替换（session-island，Hermes
session hooks f475d8c5 MIT reconcile + Rakazo thread 查找/置顶 1cf4ae33
Apache-2.0）；事件通知呈现→完整替换（notify-island，OpenMausBot inbox
a6a2b8b4 Apache-2.0 / Paperclip 76e93e69 MIT 形态，刷新仍只订阅第二批
live-updates 单事件层，禁第二轮询/SSE）；手机 Companion「保留+学形态」
→mobile-island（Rakazo mobile 信息架构 1cf4ae33 Apache-2.0 学形态，
RN 不移植；员工列表/聊天/电脑与桌面同一 island 响应式）。

真接：会话列表/搜索/查看/导出走既有 adapter 单通道
（listChatSessions/searchChatSessions/loadHistoryBySession/exportChat），
改名/删除新接既有后端 PATCH/DELETE /v1/chat/sessions/{id}（adapter
renameChatSession/deleteChatSession，非新传输）；置顶后端无端点，为本机
偏好 jarvis-session-pins-v1 并在 UI 明示（与员工置顶同口径）。通知
listNotifications/ack/ack-all/delete + push/voice 状态足真接；员工事件/
预算/后端通知 toast 收敛 jcNotifyToast 单通道。手机顶左设置、顶右单橙＋、
底左连接应用/工具/技能、菜单四项弹窗、无抽屉；桌面三区/左栏一行/菜单
四项/用量只在设置/吉祥物家族/无系统 Bot 不变。会话工具条此前被极简 CSS
隐藏致入口不可达，本片 island 工具条可见。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 948,521 | 947,720 | -801；全文 1,178,065（bundle 221,831 注入） |
| innerHTML（作者源） | 86 | 76 | -10 |
| data-act（作者源） | 141 | 124 | -17 |
| addEventListener（作者源） | 57 | 56 | -1（通知 Esc 监听并入主 Esc） |
| setInterval（作者源） | 5 | 5 | 通知/会话/手机无轮询；余健康探针/跨设备核对/录音计时/模块重试/等待，与事件无关 |
| onclick 属性 | 26 | 17 | -9 |
| data-nact / toggleDrawer / ph-drawer / phNav | 10/3/≥1/5 | 0/0/0/0 | 旧通知分发与手机抽屉整删 |
| islands dangerouslySetInnerHTML / 组件内 style | 0/0 | 0/0 | 新三 island 同守，结构化快照 |
| frontend/src/workbench 文件 | 12 | 15 | +session/notify/mobile-island |

删旧清单：jcOpenSessions/jcViewSession/jcOpenSearch/jcDoSearch HTML 字符串
版、jcMountTools innerHTML 工具条、通知 foot()/render()/card() HTML 版与
act() data-nact 分发、esc2、铃按钮 DOM 拼接、notifyBot/预算 popup 各自
innerHTML toast、手机 ph-head/ph-foot/ph-detail-top 静态 HTML、ph-drawer/
ph-scrim DOM 与 CSS、toggleDrawer/closeDrawer、navHTML 手机分支、
renderPhone 头像 innerHTML/onclick。保留项：jcPanel 面板壳（room/会话共用
唯一壳）；语音 mic/voiceBar（语音片范围，非通知面）；phOrgWrap 复制
orgWrap（组织图片范围）；setInterval 五处见上表理由。

双引擎口径（Hughes 2026-12-19 改裁「要带双引擎」，Node sidecar 引入）：
sidecar 是运行时引擎，不另建前端状态/第二通知通道/第二渲染权威、不双写。
本片契约点（sidecar 接入时只对接这些既有单通道，不新增前端通道）：
① 渲染唯一权威 React islands（session/notify/mobile 结构化快照+bridge
意图）；② 业务状态唯一 adapter/store；③ 事件唯一 live-updates 订阅
（adapter.eventStream 单消费者，通知刷新走 subscribeRefresh）；④ 会话/
通知数据唯一 adapter REST 通道（listChatSessions/searchChatSessions/
exportChat/loadHistoryBySession/renameChatSession/deleteChatSession、
listNotifications/ack/ack-all/delete）。sidecar 若承载会话/通知运行时，
须在 adapter 之后供数，前端契约不变。

## 第四批片A（设置五组 + pages35 四组 + legacy 认领 + 设备配对 island，基线 8ddaf0ed）

| 模块 | 处置 | 来源（commit/许可证） | 理由/后端契约 |
|---|---|---|---|
| 设置五组内页（通用/Bot/权限/保险库/用量） | 完整替换（第四批片A） | Rakazo bot-settings-sections 1cf4ae33 Apache-2.0；OpenMausBot SettingsPage a6a2b8b4 Apache-2.0（enterprise/ 未碰）；Paperclip settings/access 76e93e69 MIT；Hermes profiles/settings f475d8c5 MIT；OpenClaw config 66c4daa2 MIT（形态） | settings-island 唯一渲染面：五组导航/外观/通知输入/指点/系统 ops/插件/推送/Bot 提醒例程/权限/保险库行全结构化快照+bridge 意图；用量与审批档位仍各自 island 挂槽（setUsageIsland/apprTierIsland），用量只在设置；旧 body/html/tag/line、opsRender innerHTML、data-ops 分发、document toggle 监听整删；renderInto 改 flushSync 同步提交防嵌套 island 挂载竞态 |
| pages35 只读卡 a–d（例行治理/能力记忆/连接操作台/保险库时区） | 完整替换（第四批片A） | Paperclip settings surfaces 76e93e69 MIT；Hermes capabilities/settings f475d8c5 MIT | p35Snapshot/p35Action 结构化，p35CardHTML/p35b/c/dCardHTML 四函数整删，验证任务号/全局搜索词走 bridge 值不再 DOM 查询；adapter 单接缝不变，原型明示未连接。注：四卡此前在清理版未挂载（定义在、设置页无入口），本批以折叠组接通通用组 |
| global_legacy 未归属记忆认领 | 完整替换（第四批片A） | Paperclip access/claim 形态 76e93e69 MIT；OpenClaw memory 66c4daa2 MIT（形态） | legacyClaimSnapshot/legacyAction，旧 HTML 函数整删，真接 listGlobalLegacy/claimGlobalLegacy；30 天逾期默认不可见、数据保留绝不删、认领恢复可见。注：此前函数未导出、设置页 typeof 守卫恒假而永不渲染，本批显式导出接通 |
| 手机与设备配对（配对码/绑定/同步核对） | 完整替换（第四批片A） | Rakazo device/pairing 形态 1cf4ae33 Apache-2.0；OpenMausBot bot-panel a6a2b8b4 Apache-2.0 | pairSnapshot/pairAction，pairCardHTML/pairBindHTML/pairSyncRowHTML 整删；真接 listPairedDevices/createPairingCode/绑定解绑/crossDeviceVersion 既有契约，绑定按不可变 Agent ID、unknown 不冒充在线；此前卡未挂载，本批折叠组接通 |
| 推送行 / 提醒例程行 / 插件状态 / ops 行 | 完整替换（第四批片A，随设置内页） | Paperclip notifications/access 76e93e69 MIT；Hermes routines f475d8c5 MIT | pushSnapshot/reminderSnapshot/pluginSnapshot/opsSnapshot 结构化，旧 HTML 函数整删；表单值走 bridge 不再 getElementById 读取 |

口径同上（作者源剔除注入 bundle，基线 8ddaf0ed）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 925,552 | 904,376 | -21,176；bundle 252,773→290,561（+settings-island），全文 1,194,937，双入口 md5 c3551e21 相等 |
| innerHTML（作者源） | 72 | 69 | -3（opsRender/设置双端清空/point-bar 保留等余项为未替换面） |
| data-act（作者源） | 114 | 80 | -34（设置/p35/pair/rr/push/plugin 全改 bridge 意图） |
| addEventListener（作者源） | 53 | 52 | -1（document toggle 监听删，折叠走 island onToggle 意图） |
| onclick 属性 | 18 | 15 | -3（legacy/pair 内联处理删） |
| data-ops / jc-ops | ≥1 / ≥1 | 0 / 0 | ops 改结构化快照+onOps 意图 |
| p35*CardHTML（a–d）/ legacy / pair*HTML | 4 / 1 / 3 | 0 / 0 / 0 | HTML 字符串函数整删 |
| style 块 / !important | 1 / 44 | 1 / 44 | 未新增；44 条治理实测承重保留，不盲删 |
| islands dangerouslySetInnerHTML / 组件内 style | 0 / 0 | 0 / 0 | settings-island 同守结构化快照 |
| frontend/src/workbench 文件 | 19 | 20 | +settings-island.tsx |

唯一权威：设置五组/pages35 a–d/legacy 认领/配对/ops/插件/推送/提醒
例程渲染 = settings-island；业务状态 = adapter/store + 各宿主模块
状态（p35State/legacyState/pairState/opsSt/pluginSt/pushState/rrState
只出结构化快照）；事件 = live-updates 单订阅（本批未新增通道）；
用量/审批档位 island 不变、只挂槽。外观保最新形态：菜单工作/组织
架构/连接模型/设置、用量只在设置、左栏一行、吉祥物家族、无系统
Bot；五组导航与组内顺序不变，p35/legacy/pair 以折叠组接通（此前
未挂载，属接通既有面非新增导航）。

双引擎契约点（sidecar 接入只对接既有单通道，不新增前端通道）：
① 渲染唯一权威 React islands（settings-island 结构化快照+bridge
意图）；② 业务状态唯一 adapter/store + 宿主快照；③ 事件唯一
live-updates 订阅；④ 数据唯一 adapter REST（listGlobalLegacy/
claimGlobalLegacy、listPairedDevices/createPairingCode/绑定、
crossDeviceVersion、ops*/startupPlugins、push 订阅、routines/
reminders、pages35 各只读端点）。sidecar 若承载设置/配对/认领
运行时，须在 adapter 之后供数，前端契约不变。Space 后加：既有
Space 门（认领目标空间、绑定空间校验、提醒例程 space_id）保留
不回退，未扩 Space 工作。

保留项：p35e/p35f 可操作卡（写动作面，另批 island 化，本批未动）；
fileCardHTML/advCardsHTML 文件区卡（另批）；ownQuickHTML 保险库
快捷面（保险库页范围）；innerHTML 69/data-act 80/监听 52 为其余
未替换面，按剩余顺序逐批下降。
## 第四批片B（组织架构/Living 舞台/导航/空间/保险库条目，基线 8ddaf0ed）

处置更新：组织图「Paperclip 算法已移植、渲染字符串」→org-stage
island 完整替换渲染（Paperclip org-chart layout.ts 已移植算法
76e93e69 MIT 复用，宿主只算布局快照）；Living 舞台/空间页
→island（OpenMausBot room/GroupView a6a2b8b4 Apache-2.0 形态，
enterprise/ 未读，协作靠拢数学移入 island useEffect）；导航菜单
四项/空间列表/空间卡页→island；保险库条目列表（entryHTML/html）
→island（adapter vault 单通道不变，弹窗表单保留 data-vault-act
单分发、列表意图走 bridge）。外观保三区/左栏一行/菜单四项/
吉祥物家族；Space 后加口径：不扩 Space 工作，既有 Space 门
（成员归属/own 徽标/导入归属选择）原样保留不回退。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 925,552 | 916,448 | -9,104；全文 1,195,719（bundle 266,606 注入） |
| innerHTML（作者源） | 72 | 59 | -13（org/nav/company/space/vault/phOrg 复制全删） |
| data-act（作者源） | 114 | 99 | -15（pick/show/openCompany/back/add/send/compToggle） |
| addEventListener（作者源） | 53 | 51 | -2（保险库 document change/input 删，island onChange） |
| style 块 / !important | 1 / 44 | 1 / 44 | 未新增（!important 归 cards-css 片）；island 组件内 style 块 0、dangerouslySetInnerHTML 0 |
| frontend/src/workbench 文件 | 19 | 20 | +org-stage-island.tsx |

删旧清单：companyHTML/stageHTML/nodeHTML/navHTML/entryHTML/
compToggleHTML/avHTML/stateBadgeHTML/avatarIMG/memberFace/
layoutCollab/visInput/jcToggleCompPanel + .comp-toggle 死 CSS、
renderPhone phOrgWrap innerHTML 复制、空间任务 onchange/空间聊天
onkeydown 内联、保险库 document change/input 监听与列表
data-vault-act 分支（弹窗 cancel/save/gen/use-send/del-confirm
保留单分发）。唯一权威：org/nav/space/company-stage/vault-entry
渲染 = org-stage island；业务状态仍 adapter/store（companies
本地协作数据如实标注、vault st/adapter 单通道）；事件仍
live-updates 单层（Living avatarStream + subscribeRefresh 不变）。
保留项：PaperclipOrgLayout/JarvisFormat 宿主算法（已移植真源）；
ownPickHTML/ownBadgeHTML 供弹窗/设置未替换面（列表面改结构化
快照）；建空间/保险库弹窗表单字符串（弹窗面另批）；jcSpaceMenu
空间选择菜单（左栏一行入口，另批）。
验证：npm ci + build:islands canonical（vite 266,606B 注入）、
typecheck 干净、sync 双入口 md5 35044abd 相等；pytest islands+
paperclip+preview+vault 契约 29 过（sup esc/comp-close 两项基线
即败，非本批）；Playwright 桌面1440/手机390 空态→创建→菜单
四项→组织图→建空间→Living 舞台→派活→空间聊天→空间卡页→
保险库添加条目→旧状态重载，零 pageerror，截图
shots-fe4-org-stage/（verify_org_stage.py）。
双引擎口径（Hughes 2026-12-19「要带双引擎」）：Node sidecar 为
运行时引擎，前端不另建状态/第二渲染/第二通知通道、不双写。
本片 sidecar 契约点登记（不新增通道）：① 渲染唯一权威 React
org-stage island（结构化快照+bridge 意图）；② 业务状态唯一
adapter/store；③ 事件唯一 live-updates/avatarStream 既有订阅；
④ 数据唯一既有 adapter 通道（listCompanies/createCompany、
vaultStatus/listVaultEntries/createVaultEntry/updateVaultEntry/
deleteVaultEntry/vaultUnlock/vaultLock/vaultExportMasked/
importVaultEntries/requestVaultUse/generateVaultPassword）。
sidecar 若承载 org/space/vault 运行时，须在 adapter 之后供数，
前端契约不变。Space 隔离后加，既有门不回退。
## 第四批片C（杂项卡片 island + !important 清除，基线 8ddaf0ed）

模块处置：advCardsHTML/fileCardHTML/pluginStatusCardHTML/pushRowHTML/
reminderRoutineHTML/tasksHTML/ownBadgeHTML/ownPickHTML/ownQuickHTML/
avHTML（死代码）/stateBadgeHTML 共 11 个旧 HTML 字符串渲染器整删，
统一收敛为 frontend/src/workbench/cards-island.tsx 单一 React island
（PluginCard/PushRow/ReminderCard/FileCard/OwnQuickCard/BcTasks/
OwnBadge/OwnPick/StateBadge，renderCardIsland 单入口）。来源：
Paperclip（MIT，76e93e69）卡片/行组件形态 + Rakazo（Apache-2.0，
1cf4ae33）结构化快照+bridge 意图形态，归属头已登记；enterprise/ 未用。
此前 plugin/file/adv/ownQuick 四面为孤儿面（设置重构后无挂载点），
本批恢复挂载：设置·通用系统折叠（plugin/file）、通用通知区（push）、
Bot 组（reminder）、保险库组（ownQuick）、bc 操作台双面板（bcTasks）、
组织图节点（stateBadge）、保险库条目/表单/导入与 p35f（ownBadge/
ownPick）。状态唯一 adapter/store（window.__jcCards 注册表只登记
snap/bridge 构建器，不存业务状态副本）；事件唯一 live-updates；
凭据内存态只发后端即清、密码框 type=password autoComplete=off、
文件预览截 8000 字只读、诚实空态文案与旧版逐字一致。
双引擎 sidecar 契约登记：cards island 为 Node/Vite 组件层，sidecar
只接同一 adapter/event 契约供数，不另建渲染/状态/通道。Space 后加：
归属选择/徽标只展示既有 scope 标签，服务端为隔离权威，本批不扩
Space 模型、既有 Space 门不回退。

!important 44 条逐条实验（多状态 computed-style+rect 快照，桌面/
手机/reduced-motion × 空态/创建/聊天/forced/菜单/设置四组/组织/
应用；逐条剥除后 0 diff 才删，toast 动画时序噪声单列）：删 29 条
（toast pointer-events、bot 头像动画、spaces-sec、chatTools.on、
no-emp compPanel 两份重复、menuPop top、reduce-motion 类动画/过渡、
space-sel padding 两处、modal 定位两处、scrim 动画、jc-sub-ico
width、bc-acts grid、chip pressed 三处、小屏 cards 列、ic-danger
两处、field-err、modal overflow、adv-summary、phComp display、
jc-switch min-height 及整条重复规则、set-wrap 桌面列），44→15。
保留 15 条及理由：select padding-right（承重，剥除宽度变）、
prefers-reduced-motion 全局动画/过渡/滚动三条（承重）、no-emp
compPanel/chat-top/composer 一份（唯一保留份）、jc-apps-cat grid
（后置 flex 同特异度覆盖，静态承重）、body.mobile phComp 显/隐
两条（承重）、avgrid 四列（承重，剥除 modal 高度变）、ls-stage
reduced-motion 三条（Living 面未在实验状态内，静态保留）、
set-wrap 小屏单列（承重）、body.mobile button 44px 高/宽两条
（承重，触控目标）。未命中实验状态的条目（jc-sub-ico/ic-danger/
adv-summary/jc-switch）经静态级联证明无竞争声明或特异度胜出后删。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
| 作者源字节 | 925,552 | 919,047 | -6,505；全文 1,195,886（bundle 276,785，+24,012 cards island） |
| innerHTML（作者源） | 72 | 72 | 持平（删旧 6 处、宿主挂载新增 6 处） |
| data-act（作者源） | 114 | 95 | -19 |
| addEventListener（作者源） | 53 | 53 | 持平，无新增监听 |
| !important（作者源） | 44 | 15 | -29，逐条实验见上 |
| style 标签 / Observer | 1 / 0 | 1 / 0 | 持平 |
| islands dangerouslySetInnerHTML | 0 | 0 | cards island 同守 |
| frontend/src/workbench tsx | 15 | 16 | +cards-island.tsx |
| 双入口 md5 | 9a01af1e… | 02175d42… | ui2-clean 与 ui2-workbench 一致 |

保留项清除计划：innerHTML/listener 余量属他片范围（settings/org/
console-retire 并行片）；ls-stage 三条待 Living 面纳入实验状态后
复核；与 settings/org 并行片冲突面为设置 body 占位符、nodeHTML/
renderOrg 一行、p35f ownPick 两处，合并时语义合并。

## 第四批语义合并（片A settings + 片B org + 片C cards）

唯一权威：settings-island 只留五组骨架/ops/pages35 a–d/legacy
认领/设备配对，plugin/push/reminder/file/ownQuick 只在
cards-island 渲染（settings 骨架 data-jc-card 槽位，jcMountCards
单挂载）；ownBadge/ownPick/stateBadge 以 cards-island 组件为准，
org-stage island 直接复用（删内联徽标/导入归属 select 复制，
无宿主的 ownBadge/stateBadge 占位分支与 jcOwnBadgeHost 整删）；
nodeHTML/entryHTML/advCardsHTML 不复活（org/vault island 为准）；
提醒表单值走 bridge（受控输入），push/reminder 加载只由
renderSettings 的 pushEnsureLoad/rrEnsureLoad 单触发。
!important 15 以片C为准。

| 指标 | 基线 8ddaf0ed | 合并后 | 说明 |
|---|---|---|---|
| 作者源字节 | 925,552 | 890,095 | 全文 1,204,493，bundle 295,809（vite 注入） |
| innerHTML（作者源） | 72 | 56 | |
| data-act（作者源） | 114 | 51 | |
| addEventListener（作者源） | 53 | 50 | |
| !important（作者源） | 44 | 15 | 片C 逐条实验 |
| 双入口 md5 | — | ea2c23ae | ui2-clean 与 ui2-workbench 相等 |
| frontend/src/workbench 文件 | 19 | 22 | +settings/org-stage/cards island |

验证：typecheck 干净、canonical build:islands 注入、sync 双入口
md5 相等；契约测试直跑见合并提交说明。console 片与 integration
合并由协调员后续做，本合并未动固定名/staging/releases/latest。

## 第五批片A（fe5/fixes-20261219，基线 590cb665）

观察 4 项根因修 + p35e/f 可操作卡 island 化：p35e/f 此前 HTML
渲染函数已无挂载入口（第四批片A 设置 island 化后孤儿化、动作不可达），
本片删两 HTML 函数、settings-island 新增 e/f 两折叠结构化渲染
（P35OpsFold，复用 cards-island OwnPick），宿主 p35OpsSnapshot/
p35OpsAction 快照+意图桥，动作逻辑仍 p35e/p35f Load/Act/Do 经
JarvisAdapter 单接缝真接（原型明示未连接、不 Mock）；表单值经
payload 同步 forms，密钥/技能文件瞬态 payload 传入后即清，
不进 forms/localStorage/日志。双引擎：Node/Vite 组件层唯一渲染，
sidecar 只接同一 adapter 契约；Space 归属仍 ownPick 既有单通道、
隔离权威在后端（Space 后加，不扩）。
观察修：①手机创建后经 pick() 单通道进聊天详情（原只 show 桌面
chat、手机停列表）；②空态会话工具条 jcChatTools 并入既有
body.no-emp 隐藏规则（与 chat-top/composer 同规则，不新增
!important）；③折行根因：保险库卡标题 flex-basis 160px（徽标整组
折行、标题不被挤）、手机聊天头 who/state 单行省略（title 全文）、
手机 composer 密度收紧（padding/gap/chip 内距，触摸高 44 不变）
placeholder 完整显示、保险库 cards 网格手机单列；④提醒输入稳定 id rrReminderText+aria-label
（cards-island 受控输入，脚本/测试断言同口径）。

| 指标 | 基线 590cb665 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 890,095 | 874,940 | 全文 1,204,353，bundle 306,929 |
| innerHTML（作者源） | 56 | 56 | 未增 |
| data-act（作者源） | 51 | 49 | p35e/f 两 HTML 函数整删 |
| addEventListener（作者源） | 50 | 50 | 未增 |
| !important（作者源） | 15 | 15 | 未增 |

验证：canonical build:islands（48 modules）+ typecheck 干净 +
sync 双入口 md5 相等；契约直跑 frontend-five-islands +
pages35（基线即败 c 组 getSharedThread 两项除外）；Playwright
桌面1440/手机390 实拍零 pageerror，截图
shots-frontend-five5-20261219/。未动固定名/staging/releases/
latest，未正式发布，enterprise/ 未碰。
## 第五批片B 弹窗表单 + jcSpaceMenu（fe5/modals-20261219，基线 590cb665）

唯一权威：frontend/src/workbench/modal-island.tsx（Rakazo
create-bot-dialog 1cf4ae33 / OpenMausBot NewBotDialog a6a2b8b4
Apache-2.0 表单流，Paperclip 76e93e69 MIT 确认框形）结构化渲染
全部剩余弹窗表单：派任务、归档/删除员工确认、建空间、开放/撤销
全部权限确认、保险库添加/编辑/明文查看/让员工使用/删除确认、
负责人创建员工草稿确认、任务日志、全局搜索对话框、
inlineConfirm、jcSpaceMenu 空间菜单。宿主单入口 jcOpenModal
（closeModal 统一卸载 island，明文/密钥 DOM 关闭即清）；提交经
bridge 回既有单 adapter 通道（assignTask/archiveEmployee/
deleteEmployee/createCompany/grantAllPermissions/
revokeAllPermissions/createVaultEntry/updateVaultEntry/
getVaultEntry/requestVaultUse/deleteVaultEntry/
generateVaultPassword/createEmployee/replayTask），状态权威仍
adapter/store，live-updates 单事件层不变，OwnPick 复用
cards-island 不复制。删旧：vault modal(htmlStr) 字符串通道、
fieldInputs/collect、showModal(inner)、jcDispatchGo/
jcDraftConfirm DOM 读值、data-vault-act 分发、弹窗内
data-act 按钮（closeModal/doArchive/doDelete/jcToggleOn/
confirmCreateCompany/perm*Confirm）、创建表单校验增强器
（与 create/profile island 内建校验重复，need-fill CSS 同删）、
重复 Esc/scrim 监听各一。密钥只存组件 state、提交后清空，
演示模式不保存凭据明文口径不变；Space 后加（既有空间门保留，
不扩 Space 工作）；双引擎口径不变（React islands 唯一组件
权威、Vite/Node 唯一构建权威，sidecar 不另建渲染/状态通道）。

| 指标 | 基线 590cb665 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 890,095 | 878,896 | -11,199 |
| innerHTML（作者源） | 56 | 42 | -14 |
| data-act（作者源） | 51 | 36 | -15 |
| addEventListener（作者源） | 50 | 41 | -9 |
| !important（作者源） | 15 | 15 | 未增 |
| islands dangerouslySetInnerHTML | 0 | 0 | modal island 同守 |
| bundle / 全文 | 295,809 / 1,204,493 | 307,279 / 1,205,539 | +modal island |
| 双入口 md5 | ea2c23ae | 307b909b | ui2-clean 与 ui2-workbench 相等 |
| frontend/src/workbench 文件 | 22 | 23 | +modal-island.tsx |

验证：npm ci 后 canonical build:islands（49 modules）+
typecheck 干净、sync 双入口 md5 相等、契约直跑 18/18
（test_frontend_five_islands 含新增 modal 片断言）、作者脚本
27 段 node --check 全过；Playwright 双端实拍见
shots-frontend-five5-20261219/。剩余作者面：bot 上下文菜单/
jcAppsPop 弹窗、walkfix enhanceAdvanced/enhanceModal 增强器、
mention/attach/next-steps 等 innerHTML、p35e/f（片A）、
console 删除 8 步（片C）。未动固定名/staging/releases/latest，
未正式发布，enterprise/ 未碰。
## 第五批片C 全球前端候选逐面审（2026-12-19，基线 590cb665）

口径：只在真替换删旧时引入（删旧实现 + SBOM/NOTICE + 双端实拍）；
不为凑数装包。五候选 SPDX 均为 MIT，许可证无障碍，裁定全为
**暂不采用**（无真替换面），触发条件登记如下。现有面：org 图 =
Paperclip 布局算法（MIT 已移植）+ org-stage island 只读渲染；
编辑 = 文件只读预览（截 8000 字）+ 表单 textarea，无代码编辑面；
终端 = terminal island argv 请求/响应（非 pty，后端无字节流契约）；
Living = org-stage island DOM/CSS 吉祥物 13 状态、少量成员。

| 候选 | SPDX / 体积 | 对照现有面 | 裁定与触发条件 |
|---|---|---|---|
| React Flow @xyflow/react | MIT；259KiB min / 87KiB gzip（13.1.0）+ 归属链接要求（移除须订阅） | org 图只读树布局，无拖拽/连线/节点编辑需求；引入删不掉 Paperclip 布局算法（仍需算树），只叠渲染层 = 重叠 | 暂不采用。触发：可编辑工作流/组织拖拽改派需求成立时，整替 org 渲染并删旧渲染、登记 SBOM/NOTICE、双端实拍 |
| Monaco Editor | MIT；≥1.5MB min 起、完整数 MB + 语言 web workers；官方不支持移动浏览器 | 无代码编辑面可替（文件只读预览）；单文件注入架构装不下 worker 分片，手机 Companion 直接冲突 | 暂不采用。触发：真实文件编辑面立项 + 懒加载分片架构（非单文件注入）先行；届时与 CodeMirror 6 一并比选 |
| xterm.js @xterm/xterm | MIT；约 265KB bundle、零运行时依赖 | 后端 argv 请求/响应、无 pty 字节流，xterm 需 pty 原始字节（onData/write）；现 island 头注释已登记此契约缺口，装上只能假终端 | 暂不采用。触发：pty 流契约落地（双引擎 sidecar node-pty 或等价）时整替 terminal island 渲染、删旧回滚渲染 |
| PixiJS | MIT；913KB raw / 255KB gzip（8.23.0 全量） | Living 为 DOM/CSS 少量吉祥物 + 13 状态真事件，无粒子/数百精灵性能证据；canvas 化丢 DOM 可达性与点击语义 | 暂不采用。触发：Living 规模/帧率实测证明 DOM 不够（数百同屏动体）时整替舞台渲染层 |
| OpenBone @openbone/player | MIT（UXCentury/open-bone，v0.4.x、约 78 stars，年轻项目）；体积未核（未引入不装包实测） | 吉祥物为静态 PNG 家族 + 13 状态，无骨骼 rig 资产（分层骨骼 POC 未完成）；引入无资产可播、删不掉现状态图 | 暂不采用。触发：分层骨骼资产管线产出真 rig 后，先 POC 对照现 13 状态，再议整替 Living 动画层 |

计数：本批不改作者源，innerHTML/data-act/listener/!important
不增（56/51/50/15 基线口径不变）；frontend 依赖零新增，
package.json 不动，SBOM/NOTICE 无新增义务。双引擎/Space 后加
口径不变：候选触发时均接既有 adapter/event 单通道，不另建状态。
## 第六批片A bot 上下文菜单 + jcAppsPop（fe6/menus-20261219，基线 6e64d032）

唯一权威：frontend/src/workbench/menus-island.tsx 结构化渲染
bot 右键/长按上下文菜单（置顶/取消置顶、移至空间子菜单含
暂不归属/当前空间勾选/无空间禁用态、标未读/已读、新窗口打开、
复制对话 ID、从侧边栏隐藏、删除）与底部连接应用/工具/技能
弹层（jcAppsPop）。宿主只组结构化快照（pinned/unread/
companyId/spaces）与转发意图：移至空间经 JarvisAdapter.
updateEmployee 单接缝真接后端、删除经 deleteEmp 既有确认流、
复制经 JarvisClean.copyText、置顶/未读/隐藏为本机偏好
jarvis-bot-prefs-v1（口径不变）；状态权威仍 adapter/store，
live-updates 单事件层不变，showMove/typeahead 仅瞬态视图态。
键盘 ArrowUp/Down/Home/End/Escape/Tab 与打字跳转在 island
React onKeyDown 内，typeahead 逻辑仍 JarvisClean.ui 单工具
（OpenMausBot 移植）经 bridge 传入，不复制实现。删旧：菜单
HTML 字符串拼装与 innerHTML 注入两处、data-a/data-move/
data-apps-pop 分发、桌面 apps-grid 的 data-act 触发（改
appsGridBtn + JarvisClean.onClick 单通道，手机 .apps-grid
仍 mobile island onApps 同入口）、菜单重复 document keydown
监听、.jc-menu/.apps-pop 的 display:none+.on 显隐切换（改为
打开时挂载/关闭时卸载，jcClosePops/Escape 经 jcCloseAppsPop
统一卸载）。工作台外观保护：jc-menu/apps-pop 既有 CSS 与
三区/左栏一行/底部连接应用工具技能/手机 Companion/吉祥物
家族不变；Space 后加（移至空间为既有功能保留，不扩 Space
工作）；双引擎口径不变（React islands 唯一组件权威、
Vite/Node 唯一构建权威，sidecar 不另建渲染/状态通道）；
全球候选无真替换面，零装包。

| 指标 | 基线 6e64d032 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 863,741 | 861,723 | -2,018（口径：ui2-clean/index.html 剥 bundle 区） |
| innerHTML（作者源） | 42 | 40 | 菜单/apps 弹层两处整删 |
| data-act（作者源） | 34 | 33 | apps-grid 触发改单通道 |
| addEventListener（作者源） | 41 | 40 | 菜单重复 keydown 监听整删 |
| !important（作者源） | 15 | 15 | 未增 |
| islands dangerouslySetInnerHTML | 0 | 0 | menus island 同守 |
| bundle 区 / 全文（字节） | 341,604 / 1,205,399 | 344,310 / 1,206,087 | +menus island |
| 双入口 md5 | 169270fc | d5c4f032 | ui2-clean 与 ui2-workbench 相等 |
| frontend/src/workbench 文件 | 23 | 24 | +menus-island.tsx |

验证：npm ci 后 canonical build:islands + typecheck 干净、
sync 双入口 md5 相等、契约直跑 test_frontend_five_islands
20/20（含新增 menus 片断言）；Playwright 桌面1440/手机390
各 9 张零 pageerror（空态→创建→右键菜单全项→移至子菜单→
键盘 Escape 关闭→置顶/取消→未读/已读→删除确认取消→apps
弹层→工具页→外部点击关闭→旧状态重载），截图
shots-frontend-five6-20261219/verify_menus.py。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。
剩余作者面：walkfix 增强器、mention/attach 等 innerHTML、
console 步1/3-6/8 治理串行。
## 第六批片B walkfix 增强器 island 化/删旧（fe6/walkfix-20261219，基线 6e64d032）

walkfix-js 增强器段整删，逐项处置：① nav/comp 委托与 org-stage/
computer island 自带 onClick 双触发（show 双调、comp-expanded 双
toggle 抵消致展开失效）整删；⑤ attach + module5 mention/chips →
composer-island.tsx（OpenMausBot mention 形 a6a2b8b4 Apache-2.0，
pendingAttach 状态权威仍宿主、上传走既有单 adapter 通道，删
document change/input 拦截与 innerHTML/data-act 渲染）；⑥
next-steps → org/usage island 空态结构化渲染（usage 旧 guide 因
show('usage') 重定向 return 从未触发，现空态直接渲染）；⑦
enhanceModal → create/modal/profile island 自渲染 modal-close，
profile 查看/编辑 modal-foot 并回源，宿主只留 scrim 点击关；
⑧ compressModels → connect island 源文案改短保诚实（未接通真实
测试/未接通后端/模型编号 label+hint，旧增强器删诚实标注的做法
不保留）；⑨ dedupeCreate 死代码整删（chatActs 只剩员工资料、
onboard/empty-short 无渲染源，CSS 同删）；⑩⑪ enhanceAdvanced →
profile island（工具权限由权限方案派生删 fToolPerm select、审批
三选项+hint 含保留边界/敏感类/live-demo、备用≠主模型禁用+重置
提示；供应商自动带出为死分支——profile 模型 select 无 fModel id
从未执行——不复活，供应商标识不可变口径不变）。聊天面板壳
jcPanel HTML 字符串单例 → session-island mountChatPanel（会话/room
双挂载点单壳）。jcFixInherit/onboarding 守卫/syncCreateEntry 三
死增强器整删。!important 逐条 computed-style 实验（桌面1440/手机
390/reduced-motion 三态+定向状态，脚本 shots-frontend-five6-
20261219/important_experiment*.py）：删 6 条 0-diff（no-emp
display、phComp 双条联合、set-wrap 列、ls-stage reduced 双条与
全局规则冗余），留 9 条理由：select padding-right（34→12 diff）、
全局 reduced-motion 3 条（transition 复活 0→0.12s diff，无障碍
覆盖）、jc-apps-cat（片A jcAppsPop 面不碰）、avgrid 4 列（7 列
diff）、ls-actor transform（内联 transform 兜底）、mobile button
min-height/min-width（各 1 元素 diff，44px 触达）。全球候选默认
不装（无真替换面，口径不变）。双引擎/Space 后加/工作台外观保护
不变；片A bot 上下文菜单+jcAppsPop 未碰。

| 指标 | 基线 6e64d032 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 863,741 | 850,048 | -13,693 |
| innerHTML（作者源） | 42 | 30 | -12 mention/attach/panel/guide 等 |
| data-act（作者源） | 34 | 31 | -3 jcDropAttach/jcPickMention/jcCloseChatPanel |
| addEventListener（作者源） | 41 | 37 | -4 拦截/增强器监听（composer DOMContentLoaded +1） |
| !important（作者源） | 15 | 9 | -6 实验 0-diff，留 9 理由如上 |
| islands dangerouslySetInnerHTML | 0 | 0 | composer/panel 同守 |
| bundle 段 / 全文（字节） | 341,604 / 1,205,399 | 345,463 / 1,195,565 | +composer island，作者源删旧更多 |
| 双入口 md5 | 169270fc | f05d511d | ui2-clean 与 ui2-workbench 相等 |
| frontend/src/workbench 文件 | 23 | 24 | +composer-island.tsx |

验证：canonical npm run build:islands（50 modules）+ typecheck
干净、sync 双入口 md5 相等、契约直跑 test_frontend_five_islands
20/20（pytest 经 conftest 因 sparse 缺 scripts/ 报错，定式直跑）、
作者脚本 25 段 node --check 全过；Playwright 桌面1440/手机390
各 13 张零 pageerror、34 项断言全过（shots-frontend-five6-
20261219/verify_fe6_walkfix.py，tools-venv playwright +
chromium_headless_shell-1255 缓存，原型模式诚实态）。剩余作者面
innerHTML30/data-act31/listener37/!important9：静态壳 data-act
（菜单/派任务/发送/手机头）、语音/通知/全局搜索等模块 innerHTML、
bot 上下文菜单+jcAppsPop（片A）、console 步1/3-6/8 治理串行。
观察：create island 吉祥物按钮无名字 span（.avopt span CSS 在、
profile 编辑有名字），与定版「吉祥物带完整名字」有缺口，未在本片
改（visual 线在途防撞），交协调员裁定。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第七批片A create 吉祥物名字 + 语音 island（fe7/create-voice-20261219，基线 01941d81）

① create-island 吉祥物按钮补完整名字 span（与 profile 编辑同形，
.avopt span 既有 CSS 单权威，aria-label/title/role=radio/
aria-checked 保留）：桌面 7 列/手机 4 列 14 款名字完整不截断
（Playwright 逐项量测 span scroll 尺寸），手机弹窗可滚动露出末行。
② 模块13 语音 island 化：新建 voice-island.tsx 单权威渲染麦克风
按钮 + 聆听条，删宿主 voiceBar innerHTML 与 mic 按钮 innerHTML
svg；静态挂载点 voiceMicDesk/Ph、voiceBarDesk/Ph（display:contents，
形态不变）。宿主只持有录音状态、真计时（recStartedAt 派生
elapsedSec 快照 250ms 推送）、转写走既有单 adapter 通道
JarvisAdapter.voiceTranscribe；island 无传输/无计时器/无业务状态，
聆听只在真录音时显示，演示模式点击如实 toast 不假聆听。
双引擎/Space 后加/工作台外观保护不变；通知/全局搜索（片B）、
静态壳清仓（片C）未碰。

| 指标 | 基线 01941d81 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 848,101 | 847,660 | -441 |
| innerHTML（作者源） | 28 | 26 | -2 voiceBar/mic 按钮 |
| data-act（作者源） | 30 | 30 | 未增 |
| addEventListener（作者源） | 36 | 36 | 未增 |
| !important（作者源） | 9 | 9 | 未增 |
| islands dangerouslySetInnerHTML | 0 | 0 | create/voice 同守 |
| bundle 段 / 全文（字节） | 348,222 / 1,196,323 | 349,580 / 1,197,240 | +voice island，作者源删旧 |
| 双入口 md5 | 6111dea9 | ab2c2389 | ui2-clean 与 ui2-workbench 相等 |
| frontend/src/workbench 文件 | 25 | 26 | +voice-island.tsx |

验证：canonical npm run build:islands（52 modules，借主树
node_modules）+ typecheck 干净、sync 双入口 md5 相等、契约直跑
test_frontend_five_islands 22/22、作者脚本 23 段 node --check
全过；Playwright 桌面1440/手机390 各 4 张零 pageerror
（shots-frontend-five7-20261219/verify_fe7_create_voice.py，
create 名字逐项量测 + 语音演示诚实态，目检三区/左栏一行/
吉祥物家族 14/麦克风在 composer）。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。待串行合并。
## 第七批片B notify+search 宿主清仓（fe7/notify-search-20261219，基线 01941d81）

notify-island（面板/铃/toast 结构化快照+意图 bridge）与
modal-island mountGlobalSearch（query/cursor/上下回车）已是唯一
渲染权威，本批清宿主残留、不建第二通知/搜索通道：静态壳搜索钮
data-act+内联 SVG → modal-island mountGlobalSearchButton（bridge
onOpen 单意图）；搜索 scrim click listener 与 document keydown
重复 Esc 分支删，scrim/Esc 入 island（jc-gs-scrim onClick、box
onKeyDown Esc，输入框 Esc 去重），Ctrl/Cmd+K 宿主单 listener
保留；jcNPanel/jcGs 容器自建 DOM 删，入静态壳（同 notifyStack/
铃 span 形制）；指点聊天 bar innerHTML+内联 cssText → DOM API
结构化 + .point-bar 入唯一 style，并修 close() 以
removeEventListener 注销 JarvisClean.onClick 注册无效、pick
handler 关闭后仍 armed 的 stale listener（改 off() 注销）。
voiceBar/mic innerHTML 属 create-voice 片、静态壳其余
data-act/listener/!important 属 shell-css 片，未碰。全局 Esc 单
权威与通知外点 JarvisClean.onClick 单通道保留。

| 指标 | 基线 01941d81 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 848,101 | 847,955 | -146 |
| innerHTML（作者源） | 28 | 27 | -1 指点 bar |
| data-act（作者源） | 30 | 29 | -1 搜索钮 |
| addEventListener（作者源） | 36 | 35 | -1 搜索 scrim |
| !important（作者源） | 9 | 9 | 未增 |
| islands dangerouslySetInnerHTML | 0 | 0 | modal/notify 同守 |
| bundle 段 / 全文（字节） | 348,222 / 1,196,323 | 348,767 / 1,196,722 | +搜索钮/scrim，作者源删旧 |
| 双入口 md5 | 6111dea9 | 324c82f9 | ui2-clean 与 ui2-workbench 相等 |

验证：canonical npm run build:islands（51 modules，node_modules
借主树同 lockfile）+ typecheck 干净、sync 双入口 md5 相等、契约
直跑 test_frontend_five_islands 22/22、作者脚本 24 段 node
--check 全过；Playwright 桌面1440/手机390 各 18 项断言全过零
pageerror（通知面板/铃/toast、全局搜索上下回车/Esc/Ctrl+K/scrim、
指点 bar 关闭后 pick 解除，shots-frontend-five7-20261219/
verify_fe7_notify_search.py，原型模式诚实态）。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。
## 第七批片C 静态壳清仓（fe7/shell-css-20261219，基线 01941d81）

静态壳 data-act 属性面整删：菜单（menuBtn/floatMenuBtn）、
派任务（jcDispatchDesk/Ph）、发送（sendDeskBtn/sendPhBtn）、
手机头（.jc-ph-menu-btn ×7）、设置返回（phSettingsBackBtn）、
liveRetry、spaceSel、floatRosterBtn 改 id/class 结构化映射表
JC_SHELL_ACTIONS 经 JarvisClean.onClick 单 dispatch 分发；
创建/搜索按钮不在本片范围（data-act 各留 1，dispatch 基础设施
保留）。listener 收敛单 dispatch：foundation 新增
JarvisClean.on/onReady（同 target+type+capture+passive 只注册
一个原生监听，注册序、异常隔离、stopImmediatePropagation 停
剩余、once/off、WeakMap 桶防临时节点泄漏），resize/keydown/
change/contextmenu/touch/blur/offline/online/beforeunload/
unhandledrejection/matchMedia/serviceWorker/IME/弹窗遮罩/
DOMContentLoaded 挂载全改走单 dispatch；剩余原生监听仅
dispatch 本体（on 实现 1 + click 双相 2）、Escape（通知面）、
#q input（搜索面）、全局搜索 2、matchMedia 能力守卫 1。
innerHTML 残留清仓：清空类 14 处改 replaceChildren()；
apps loading/error 字符串改 DOM API（重试闭包绑定，删
jcOpenModule 的 data-act 字符串）；工作页 tabs/routines/
memory/files body HTML 字符串整删改 DOM API（wkEl/wkBtn/
wkInput/wkSelect/wkRow，结构/类名/data-wk-* 逐项一致，
textContent 不再需要 esc）；botconsole tmp.innerHTML 改
buildConsole DOM 构建（esc2 整删）；指点聊天 bar 改 DOM API；
两处历史注释 innerHTML 字样改「HTML 字符串」。剩余 innerHTML
3 处全在他片面（voice 2 + create 弹窗清空 1），未碰。
!important 9 逐条 computed-style 实验（桌面1440/手机390/
reduced-motion 双档 + 创建弹窗/组织/连接应用/工作表面，
全量 matched 扫描，脚本 shots-frontend-five7-20261219/
important_experiment.py）：删 1 条 0-diff——.jc-apps-cat
display:grid!important 全表面 matched 0 且全仓 grep 无渲染面
（apps island 用 .jc-apps-grid），死规则三条 + .jc-cat-h
死规则三条一并整删；留 8 条理由：select padding-right
34→12px diff（工作页 2 个 select）、全局 reduced-motion
3 条（transition-duration 0→0.24s 等 26–57 元素 diff、
scroll-behavior 4 元素 smooth 复活，无障碍覆盖）、avgrid
4 列（手机 75.5px×4→44px×7 diff，create 面）、ls-actor
transform（reduced 下内联 transform 26px 复活 diff，
中途切换 reduced-motion 兜底）、body.mobile button
min-height/min-width（44→32/0px diff，44px 触达）。
工作台外观保护：三区/左栏一行/菜单四项/底部连接应用工具
技能/吉祥物家族/手机 Companion/用量只在设置不变；与基线
同流程截图像素 diff 桌面/手机 × 空态/定时任务/连接应用
六张全 0.000%。双引擎/Space 后加口径不变，零装包。

| 指标 | 基线 01941d81 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 848,101 | 850,915 | +2,814（on dispatch + DOM 构建器，删旧抵一部分） |
| innerHTML（作者源） | 28 | 3 | 余 voice 2 + create 1（他片） |
| data-act（作者源） | 30 | 13 | 余 create/search 各 1 + dispatch 本体/注释 |
| addEventListener（作者源） | 36 | 8 | 单 dispatch 本体 + 他片面 |
| !important（作者源） | 9 | 8 | 删死 .jc-apps-cat，留 8 理由如上 |
| bundle 段 / 全文（字节） | 348,222 / 1,196,323 | 348,222 / 1,199,137 | bundle 与基线逐字一致（无 island 改动） |
| 双入口 md5 | 6111dea9 | afaf37fd | ui2-clean 与 ui2-workbench 相等 |

验证：canonical npm run build:islands（51 modules，bundle
注入后与基线逐字一致）+ typecheck 干净、sync 双入口 md5
相等、作者脚本 24 段 node --check 全过；契约直跑
test_frontend_five_islands + test_ui2_roster_dual_render
25/27（2 败基线即败：models 标记消失/switch 缓存断言，
已用 HEAD 版 index+测试复核）；Playwright 桌面1440/手机390
全按键抽样 49/49 断言零 pageerror（菜单/空间/派任务/发送/
floatBar/手机头七页/设置返回/work 四 tab+定时任务创建/
botconsole 刷新/apps loading-error-retry/指点 bar/右键菜单/
Escape/resize/旧状态重载），截图
shots-frontend-five7-20261219/verify_fe7_shell.py；
基线同流程像素 diff 六张全 0.000%（visual_diff.py）。
未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰，create/voice/notify/search 面未碰。
剩余作者面 innerHTML3/data-act13/listener8/!important8
全在他片面或 dispatch 本体，console 步1/3-6/8 治理串行。


## 第八批片A residual 清仓（fe8/residual-20261219，基线 c3e8675e）

作者源（ui2-clean/index.html 剥 bundle 区）残留逐处定位与处置：
innerHTML 1 处为 create 弹窗清空（modal.innerHTML=""）改
replaceChildren()，清零。data-act 12 处逐处：真属性 1（静态壳
create-plus 的 openCreate）、dispatch 本体 4（选择器/getAttribute）、
注释 7。处置不是保留登记而是机制整删：create-plus 改
id="createPlusBtn" 并入 JC_SHELL_ACTIONS 单 dispatch（与第七批片C
其余壳按钮同一权威），foundation 的属性动作分发
（dispatchAction/resolveAction/data-args 解析）与死代码参数编码
助手 JarvisClean.arg（全仓零调用方，git grep src/tests/docs/
frontend 核实；仅存一处基线即败的旧断言
test_ui2_suggest_voice 引用已删的 sendSuggestion 属性动作）整删，
foundation.inline.js 与 index.html 内联段同步同改（validate
逐字一致）；描述旧机制的注释改述为属性动作退役登记，历史注释
两处改词。无 island/宿主面再产出属性动作（island 意图走 bridge
回调），DOM 实测 [data-act] 计数 0。data-act 清零。
addEventListener 7 处逐处：on 本体 1、click 双相注册 2、#q input
1、Escape keydown 1、Ctrl/Cmd+K keydown 1、matchMedia 能力守卫
1。后六处全收 JarvisClean.on 单 dispatch（click 双相改
on(document,"click",{capture})，无 on(document,"click") 直消费者
桶序不变；keydown 桶序与旧原生注册序一致；matchMedia 守卫改
try/catch 回退 addListener 保旧 Safari）。剩余 1 处为 on() 本体
原生注册点——单 dispatch 结构必需、非散落残留，保留理由登记：
它是全部 handler 的唯一原生注册通道，作者源与
foundation.inline.js 精确计数各 1，契约
test_fe8_residual_cleanup 锁死。!important 8 未碰（fe8/important
片所有）。工作台外观保护：三区/左栏一行/菜单四项/底部连接应用
工具技能/吉祥物家族 14 款名字/手机 Companion/用量只在设置不变，
零装包、零 island 源改动（bundle 重建逐字同尺寸）。

| 指标 | 基线 c3e8675e | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 854,433 | 852,655 | -1,778（删 dispatch 机制+arg） |
| innerHTML（作者源） | 1 | 0 | create 清空改 replaceChildren |
| data-act（作者源） | 12 | 0 | 机制整删，create 入壳 dispatch |
| addEventListener（作者源） | 7 | 1 | 余 on 本体单注册点（登记保留） |
| !important（作者源） | 8 | 8 | 未碰，important 片所有 |
| bundle 段 / 全文（字节） | 327,914 / 1,205,926 | 327,914 / 1,204,148 | bundle 逐字不变 |
| 双入口 md5 | 4f5c0004 | c598f3a5 | ui2-clean 与 ui2-workbench 相等 |

验证：canonical npm run build:islands（52 modules）+ typecheck
干净、sync 双入口 md5 c598f3a5 相等、作者脚本 24 段 node --check
全过；契约直跑 test_frontend_five_islands 25/25（含新增 fe8
精确计数，fe7 旧 openCreate 属性断言更新为 0）；Playwright
桌面1440/手机390 16/16 断言零 pageerror（createPlusBtn 开创建/
吉祥物 14 名/Escape 关弹窗与菜单/真创建进聊天/#q input/Ctrl+K
搜索/resize 跨 640/手机创建进聊天，DOM 无 data-act、
JarvisClean.arg 已退役），截图
shots-frontend-five8-20261219/verify_fe8_residual.py。
未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。剩余作者面 innerHTML0/data-act0/listener1
（on 本体）/!important8，console 步1/3-6/8 治理串行。
## 第八批片B !important 逐条实验（fe8/important-20261219，基线 c3e8675e）

作者源 !important 8 条逐条 CSSOM 去优先级实验（桌面1440/手机390 ×
普通/reduced-motion 四态，表面空态/创建弹窗/聊天/组织/连接应用/
设置/工作，computed-style+rect diff，animation/transition 简写整组
去优先级；脚本 shots-frontend-five8-20261219/important_experiment.py
+ probe_animation.py）。删 2 条、留 6 条：

- avgrid 手机 4 列（删）：竞争源是冗余的 body.mobile .avgrid 7 列
  规则（基线 .avgrid 本就 7 列，且 body.mobile 仅 ≤640px 触发、
  恒被 ≤700px media 覆盖；注释「改5列」与代码 7 列不符为陈旧注释）。
  整删冗余规则+陈旧注释后，media 4 列规则同特异度后置胜出，
  !important 随删。五档宽度实测列数与基线逐档一致
  （1440/701→7，700/650/390→4）。
- ls-actor reduced-motion transform（删）：真实状态下 island
  useCollabLayout 在 reduced 时本就不写内联 lean，CSS 规则只兜
  「会话中途 OS 切换 reduced」一态。改 JS 单权威：matchMedia
  change 监听，切换 reduced 时暂存并清除内联 transform、切回
  原样恢复（verify_ls_toggle.py 实拍断言全过），CSS 规则整删。
- select padding-right 34px（留）：去优先级 9/9 select diff
  （34→12/8px，宽度 76→54px），竞争源 .modal/.mh/.work-form
  select 与 .set-sel 的 padding 简写特异度更高；单条基线规则
  保证所有 select 预留 chevron 位，逐上下文改简写会复制魔法值。
- reduced-motion 全局 animation/transition/scroll-behavior（留）：
  transition 去优先级 152 元素复活（0→0.12/0.24s）、scroll 4 元素
  smooth 复活（roster/stream/ph-stream/ph-list）；animation 常规
  表面 0 diff 系无动画元素在场，探针注入可达动画类后 bob/pop/
  ls-work 三动画复活。无障碍覆盖须压过全部组件声明，
  !important 为正确工具；cascade layer 须整表入层才等效，
  86KB 样式表整表入层的治理成本高于收益，未采用、无新补丁层。
- body.mobile button min-height/min-width 44px（留）：去优先级
  min-height 10 元素 diff（liveRetry 32、set-btn 40、空态 CTA
  52→44 现行外观）、min-width 5 元素 diff（space-sel/node/
  modal-foot btn-p 的 min-width:0、空态 CTA 240→44）。手机触控
  地板须压过 ID/组件尺寸，逐竞争源加 not-mobile 作用域需改
  11 条规则且未来组件仍可破地板，保留单条保证。

| 指标 | 基线 c3e8675e | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 854,433 | 854,288 | -145；全文 1,205,926→1,206,133（bundle 含 lsLean 逻辑） |
| innerHTML / data-act / listener（作者源） | 1 / 12 / 7 | 1 / 12 / 7 | 未增 |
| !important（作者源） | 8 | 6 | 删 avgrid/ls-actor，留 6 理由如上 |
| 双入口 md5 | 4f5c0004 | b84e427c | ui2-clean 与 ui2-workbench 相等 |

验证：canonical npm run build:islands + typecheck 干净、sync 双入口
md5 相等、契约直跑 test_frontend_five_islands 25/25（含新增
test_fe8_important_cleanup）；实验复跑剩余 6 条 diff 与基线一致、
avgrid/ls-actor 已无条目；Playwright 基线同流程像素 diff
桌面/手机 × 普通/reduced × 空态/创建/设置/组织/连接应用
20 张全 0.000% 零 pageerror（visual_diff.py，toast 时序噪声
已用等待排除并目检确认）；ls-actor 实时切换断言全过。
未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。剩余 !important 6 条均为实测承重保留。

## 第九批片A !important 6 根治（fe9/important-20261219，基线 1d28958b）

剩余 6 条逐条查竞争根因后以级联层单权威根治，6→0，无保留登记：
全部组件 CSS 入 `@layer workbench`，6 条跨组件保证入顶层
`@layer guarantees`（层序 `@layer workbench,guarantees;` 胜过组件
特异度，含 ID 规则），禁止 !important 与特异度 hack 选择器。
防撞：治理 merge-20261219c 在途含旧基线 cascade 8→0，本片以
integration 现树 1d28958b 为准、未碰治理分支；串行合并时
guarantees 层为唯一权威，不双真相。

- select padding-right:34px：竞争源 .modal/.mh/.work-form select 与
  .set-sel/.chip 的 padding 简写特异度更高。只把 padding-right 一条
  移入 guarantees 层（依据：ui2-clean/index.html 层序声明
  `@layer workbench,guarantees;`），其余 select 声明（border/min-height 等）仍在
  workbench 层受组件规则正常竞争，避免整规则升层改 computed。
- reduced-motion animation/transition/scroll-behavior 三条：通用
  选择器特异度为零，任何组件声明都胜出，JS matchMedia 加类仍是
  特异度战；级联层是规范解法。整表入层后 @keyframes（23 个）在
  workbench 层内仍正常解析（探针 bob 运行中/reduced 时 none）。
- body.mobile button min-height/min-width:44px：竞争源含
  #liveBanner button（ID 特异度）、.set-ctl .set-btn、空态 CTA
  min-width:240 等，逐源改作用域未来组件仍可破地板；guarantees
  层单条保证。内联样式面已核：islands/作者 JS 无以弱于保证的值
  设置保证属性（select 内联仅 minHeight:44 等值），契约测试锁
  islands 无 paddingRight/scrollBehavior 内联。

| 指标 | 基线 1d28958b | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 854,199 | 855,084 | +885（层声明+注释）；全文 1,206,164→1,207,049，bundle 未动 |
| innerHTML / data-act / listener（作者源） | 0 / 0 / 1 | 0 / 0 / 1 | 未增 |
| !important（作者源） | 6 | 0 | CSSOM 长手展开 20→0 |
| 双入口 md5 | e5adfedd | 0e5baab7 | ui2-clean 与 ui2-workbench 相等 |

验证：无 TS 改动故 build:islands 无需重跑（bundle 区 diff 为空），
typecheck 干净（借主树 node_modules 软链，跑后已删）、sync 双入口
md5 相等；契约直跑 test_frontend_five_islands 27/27（含新增
test_fe9_important_layer_cleanup）、test_ui2_settings_groups_touch
3/3（pytest 本体因 conftest 缺 structlog 环境阻，直跑函数口径同
前批；test_fullaudit_f4 honesty 断言与 accept2 toast 断言基线即败，
非本片）；Playwright（chromium_headless_shell-1255，--no-crashpad）
桌面1440/手机390 × 普通/reduced 四态 × 空态/创建/聊天/设置/组织/
连接应用/工作 7 表面：全元素 computed-style 快照（animation/
transition/scroll + select padding-right + button min 尺寸/rect）
与基线逐项全等、截图像素 diff 28 张全 0.000%、零 pageerror；
竞争探针（#liveBanner/.set-sel/.work-form/.mh/.chip select/
modal-foot/skill-chips）基线与本片 computed 全等
（shots-frontend-five9-20261219/verify_fe9_important.py +
probe_competitors.py + compare.log）。未动固定名/staging/releases/
latest，未正式发布，enterprise/ee 未碰。!important 清零。
## 第九批片C 七对象按钮缺口真接（fe9/buttons-20261219，基线 1d28958b）

对照 BUTTONS-CATALOG-LEDGER-20261218 七对象去重矩阵与工作台实盘
（adapter 导出面逐项查 UI 调用、后端路由逐项核），A 类缺口分三档：

已接通（后端已有真接口、前端此前缺入口/死面，本批 island 化接通，
adapter 单通道、不新增一级入口、工作台形态不变）：

- 聊天停止/中断（A P0，Hermes 三态/OpenClaw/Paperclip）：此前发送中
  只能等（toast「等这一条说完」），无停止钮。composer island 在
  sending 快照下渲染「■ 停止」，宿主 abort chatStream fetch；
  后端客户端断开即置 cancel_token 按用户中断收口
  （src/gateway/chat.py chat_stream）。adapter rawFetch 转发调用方
  signal（onabort 单槽，不新增散落监听），user_aborted 与超时
  分开报错，已生成部分保留并明示「已停止生成」。
- 会话加载更早/恢复（A P1，Claude/Hermes/OpenClaw 会话族）：历史
  首屏 page_size=200 封顶，adapter loadOlderHistory
  （GET /v1/chat/history?page_size&before=olderCursor）已接但无 UI
  入口。chat island 顶部「加载更早消息」钮由 older 快照驱动，
  宿主按 seq 去重前插、游标续传，失败 toast 真因。
- MCP 编辑（A P0 连接应用/MCP 族）：此前只有添加/启停/发现/删除，
  改命令/地址/绑空间须删了重加；adapter patchMcpServer
  （PATCH /v1/mcp/servers/{name}，src/gateway/mcp.py）无 UI 入口。
  skills island MCP 行加「编辑」，弹窗与添加共用同一表单（预填、
  名称只读为后端键），保存走 PATCH，space_id 空串=解绑机主专用；
  演示模式本地编辑明示未保存。

后端无接口、如实登记不造假按钮（A 类未接通项）：

- 聊天排队/steer：后端无 queue/steer 路由（src/gateway 无命中），
  发送中提示已改明示可停止后再发，不造排队钮。
- 会话压缩/undo/retry-last：无 compact/undo 路由（presave/retract
  只撤未认领预存，非 undo）；会话新建/搜索/导出/改名/删除/置顶
  已在 session island 真接。
- 设置外观深色/English：settings island 已明示未接通禁用，
  后端无主题/语言生效面，不造假开关。
- 电脑全屏/重置（B P1）：无对应后端契约，未做。
- 文件回收站（B Library 族）：GET /v1/files/trash +
  POST /v1/files/trash/{id}/restore 存在，adapter listTrash 无 UI
  入口；属 B 类非本批 A 类范围，登记待后续批。
- usageByTask/usageReport 等 adapter 已导出未直调项：用量按任务
  已由 summary.by_task 渲染，非缺口，不重复接。

| 指标 | 基线 1d28958b | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 854,225 | 859,913 | 三缺口宿主接线+注释（+5,688）；全文 1,212,801，bundle 329,193 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体；abort 转发用 onabort 单槽 |
| !important（作者源） | 6 | 6 | 未增（本片不碰，fe9/important 另片根治） |
| 双入口 md5 | e5adfedd | c8b17bc7 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical npm run build:islands（52 modules，
bundle 329,167B 注入）、sync 双入口 md5 相等、契约直跑
test_frontend_five_islands 27/27（含新增 test_fe9_buttons_gaps_wired；
pytest 收集被 conftest fixture 环境阻，直跑函数全过）；Playwright
（chromium_headless_shell-1255 --no-crashpad，chromium-1255 全量包
不在缓存）桌面1440/手机390 各 8 张、18/18 断言零 pageerror
（shots-frontend-five9-20261219/verify_fe9_buttons.py；停止钮以模拟
liveSending+AbortController 验证点击真 abort，MCP 编辑走演示添加→
编辑预填→保存，live PATCH/abort 后端语义以契约+后端代码核实，
不在实拍冒充真后端）。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。

## 第十批片A 文件回收站入口（fe10/trash-20261219，基线 c4ce2b00）

第九批登记的 B 类缺口真接。后端实查接口已存在（src/gateway/files.py）：
GET /v1/files/trash 列表（_trash_visible 账号/Space 门：Space 私有区
仅本人/根子树、共享区成员可见、非成员不可见）+ POST
/v1/files/trash/{backup_id}/restore 恢复（viewer 恢复共享区 403、
原位置同名 409 restore_target_exists、备份缺失 500 诚实报错）。
删除链为审批→执行移进回收站，此前 adapter 只有 listTrash 无 UI、
无 restore 调用。

本片：adapter 补 restoreTrash 单通道；成果区 files-island 内加
回收站二级折叠入口（不新增一级入口、不改工作台形态，桌面右栏/
手机电脑面板同一 island）；展开才读列表（10 秒内复用），条目显示
文件名/原路径/删除人/删除时间，恢复二次确认（确认恢复到原位置），
恢复成功条目移除并 toast 原路径，失败真因上屏+重试；未连接/空/
读取中均为诚实态。后端无彻底删除/清空回收站接口，不造假钮，
界面明示「后端暂无彻底删除接口，回收站条目只能恢复」。

| 指标 | 基线 c4ce2b00 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 863,686 | 865,722 | adapter+宿主接线（+2,036）；全文 1,221,976，bundle 332,032 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体未增 |
| !important（作者源） | 0 | 0 | 未增；复用 bc-* 既有类，零新 CSS |
| 双入口 md5 | 1940ec91 | 1077c023 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical npm run build:islands（52 modules，
bundle 332,032B 注入，node_modules 借主树）、sync 双入口 md5 相等、
契约直跑 test_frontend_five_islands 29/29（含新增
test_fe10_trash_wired）；后端 trash 测试本机无 fastapi 环境未复跑
（后端零改动，Space 门以代码核实+既有
tests/gateway/test_files_space_migrate.py 登记为准）；Playwright
（chromium_headless_shell-1255 --no-crashpad）桌面1440/手机390
各 6 张、22/22 断言零 pageerror
（shots-frontend-five10-20261219/verify_fe10_trash.py；原型真路径
创建→成果区回收站展开诚实态，live 条目/二次确认/恢复意图以
island 快照 harness 验证，不冒充真后端）。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。待串行合并。
## 第十批片B 七对象按钮缺口续接（fe10/buttons-20261219，基线 c4ce2b00）

实查：他线未补 queue/steer、compact/undo 路由；文件回收站为第十批
片A（fe10/trash）在途，本片不重复。处置分三档：

已接通（真接口/真行为，island+adapter 单通道、不新增一级入口）：

- 聊天排队：发送中再发按员工入宿主队列（上限 10、附件随条），
  当前轮结束（完成/停止/失败）后顺序经同一 adapter chatStream
  真发；composer island 排队 chip 显示条数、点按清空。队列只存
  本页内存（刷新即失，chip 明示），不冒充后端持久队列——后端
  聊天是请求作用域、无后台消费者，持久队列需新 worker+计费/
  审批语义，属架构级另案登记。
- 会话压缩：新增 POST /v1/chat/sessions/{id}/compact，最小后端
  复用既有摘要权威 summarize_overflow（keep_messages 默认 12≈
  最近 6 轮，与上下文保留轮数对齐；非破坏，历史行保留供查看/
  导出/搜索，folded=0 如实报无需压缩）。顺带根治
  summarize_overflow 的 keep 语义：旧 cutoff=max_seq-keep 在跨
  会话 seq 交错时误折 keep 内消息，改按本主体条数定 cutoff。
- 撤回上一轮：新增 POST /v1/chat/sessions/{id}/undo-last，
  store delete_last_turn 删最后一轮行+FTS 同事务、摘要已折入
  被删行时整行作废按 240 窗口重建（防摘要回流）、驱逐内存
  assistant 实例下轮按新历史重建。scope 明示
  conversation_history_only：工具副作用/审计/用量不撤回。
  两路由均本人会话门（复合键命中才存在）+ space_id 时
  _assert_chat_space 第二道门；他人/跨 Space/不存在 Space
  一律中性 404 同形（负测覆盖）。
- 电脑全屏：computer island「全屏画面」钮，宿主对画面区
  requestFullscreen（纯前端、Esc 退出、拒绝时 toast 真因）。

登记不造假：

- steer（中途注入运行轮）：provider 无中途注入 API；停止+重发
  已是既有真路径，不把「停后发」冒充 steer。
- 深色：纯前端可做但属形态/视觉定版变更（整套深色令牌+双端
  视觉回归），不擅自；设置岛继续明示未接通禁用。
- English：全量 i18n（文案面数千条）非按钮级缺口，部分翻译
  即造假；继续明示未接通。
- 电脑重置：无后端重置契约，且语义含糊（关桌面/关浏览器/
  清会话？）；既有关闭桌面/关闭浏览器/暂停/接管/急停已覆盖
  可执行子集，不造复合假钮。

| 指标 | 基线 c4ce2b00 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 863,686 | 867,520 | 队列/压缩/撤回/全屏宿主接线+注释 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增 |
| 双入口 md5 | 1940ec91 | 52da3b27 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands（52 modules，
330,734B 注入）、sync 双入口 md5 相等；后端新测
test_fe10_chat_compact_undo 6/6（压缩条数语义/撤回/摘要污染/
他人与跨 Space 404）、契约 test_frontend_five_islands 29/29
（含新增 test_fe10_buttons_gaps_wired，fe9 旧断言按本批真接
更新）；双端实拍见 shots-frontend-five10-20261219/。未动
固定名/staging/releases/latest，未正式发布，enterprise/ee 未碰。

## 第十一批片A：回收站彻底删除真接（fe11/trash-purge-20261219）

基线 integration 6d9b1e97。第十批登记的「回收站彻底删除接口缺」
本批补齐，不新增一级入口（仍在成果区 files-island 回收站二级
折叠内），菜单/三区/吉祥物家族形态未动。

- 后端（src/gateway/files.py）：新增
  POST /v1/files/trash/{backup_id}/purge（单条）与
  POST /v1/files/trash/purge-all（清空），均须显式
  {"confirm": true}，未确认 400 trash_purge_confirm_required
  且什么都不删（二次确认语义服务端强制，不只靠前端）。
  授权与恢复同门：_trash_visible 不过（他人/跨 Space 猜 id）
  中性 404 与不存在同形；Space 共享区 viewer 403 明示只读；
  旧公共区只根可删。清空只删调用者可见且可删集合，不可见
  条目不删不计数，可见不可删（viewer 共享区）报 skipped，
  单条失败报 failed 名单不冒充全清。物理删除限回收站根直接
  子项，备份目录为符号链接时只摘链接不跟随删目标。真删写
  审计 log_event（files.trash.purge / files.trash.purge_all，
  含 backup_id/path/space/area/account 或计数）。
- 前端：files-island 条目加「彻底删除」、回收站头加「清空
  回收站」，均先二次确认（确认彻底删除（不可恢复）/确认清空
  （N 条，不可恢复））才发 intent；adapter 单通道新增
  purgeTrash/purgeAllTrash（body confirm:true），宿主成功移除
  条目+toast 报数（含跳过/失败），失败按操作标注真因上屏
  （彻底删除失败：/清空回收站失败：，读取/恢复失败同口径
  分开标注）；删旧「后端暂无彻底删除接口」明示文案。零新 CSS，
  复用 bc-*。

| 指标 | 基线 6d9b1e97 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 872,476 | 874,581 | adapter 双通道+宿主 purge/empty 接线 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增 |
| 双入口 md5 | 57b0d327 | ca3828dd | ui2-clean 与 ui2-workbench 相等 |

验证：canonical build:islands 52 modules bundle 333,868B 注入
（node_modules 借主树）+ typecheck 干净 + sync 双入口 md5
相等；后端新测 test_files_trash_purge 10/10（确认门/他人与
跨 Space 与私有区他人中性 404/viewer 403/公共区门/清空集合
与 skipped/符号链接不跟随/审计 log_event），契约+隔离并跑
53/53（test_frontend_five_islands 31 含新增
test_fe11_trash_purge_wired、fe10 旧断言按真接更新；
test_files_space_isolation 12）。test_files_surface 全量
240s 超时未跑完（超时前 7 过、无 trash 用例，本批为加法路由），
未冒充通过。双端 1440/390 各 7 张 30/30 零 pageerror
（shots-frontend-five11-20261219/verify_fe11_trash_purge.py，
原型真路径+island harness，不冒充真后端）。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰，
主树脏态未碰。待串行合并。
## 第十一批片B steer/深色/English/电脑重置（fe11/buttons-20261219，基线 6d9b1e97）

实查四项后端契约后分两档处置，能真接的真接、不能的登记触发
条件，不造假钮、不新增一级入口、工作台最新形态不回退。

已接通（island+adapter 单通道）：

- steer（队列中消息改向/插队）：排队 chip 改为打开排队面板
  （composer island，列出每条文本/附件数）；先发=移到队首
  （当前轮结束后先发）、改向发送=移到队首并停当前轮、既有
  drain 紧接着真发该条、删除=删单条、清空排队保留。宿主
  jcQueueItems/jcPromoteQueued/jcSteerQueued/jcRemoveQueued
  操作同一 liveQueue 权威，发送仍经同一 adapter chatStream。
  如实标注：这是队列改向，不是 provider 中途注入（该 API
  仍不存在，不冒充）；队列仍只存本页内存，面板明示刷新即失。
- 电脑重置：computer island「重置电脑」钮（仅桌面/浏览器/
  终端任一在跑时出现，页内二次确认明示未保存页面状态会丢）；
  宿主 compAction("reset") 组合既有契约顺序执行：关终端
  （POST .../terminal/sessions/{sid}/close）→关浏览器
  （POST .../browser/close）→关桌面会话
  （POST /v1/desktop-control/sessions/{sid}/close）→同 Space
  重开新桌面会话（白名单+Space 桌面门照旧）。任一步失败即停
  并报明哪一步，重开失败如实报旧会话已关闭可重试，不冒充
  重置成功。顺带根治 adapter desktopOpen 未传 space_id：
  Space 桌面门 fail-closed（空 Space 读 OFF），旧形状开启/
  重开恒被拒；现 desktopOpen(id, spaceId) 传员工 spaceId，
  开启桌面与重置重开共用。Space 负测：重开到开关未开的
  Space 或无 Space 均 403，同 Space 重开得新 session_id
  （tests/test_fe11_computer_reset.py 2/2）。

登记不造假（触发条件）：

- 深色：实测作者源 CSS 86,888B、var(-- 引用 1,007 处、
  :root 变量 88 个，但硬编码色 109 处 hex+28 处 rgb/rgba、
  无 prefers-color-scheme、无 data-theme 切换面。做深色=
  整套深色令牌+硬编码色逐处归令牌+双端视觉回归，属形态/
  视觉定版变更，Hughes 批准后才动；设置岛继续明示
  「深色外观未接通」禁用，不擅自改外观。触发：Hughes 批准
  深色形态变更后立项（令牌化先行，再加切换）。
- English：实测作者源+岛 CJK 约 39,465 字、岛中文字符串
  约 1,028 条、无 i18n 层/语言包。部分翻译即造假；设置岛
  English 选项继续禁用明示未接通。触发：全量 i18n 立项
  （文案抽取+语言包+双端逐面回归）后接入，不做按钮级
  半翻译。

| 指标 | 基线 6d9b1e97 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 872,476 | 876,745 | 队列面板 CSS+steer/重置宿主接线 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体，未增 |
| !important（作者源） | 0 | 0 | 未增 |
| 双入口 md5 | 57b0d327 | 038a644f | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands（52 modules，
335,330B 注入）、sync 双入口 md5 相等；契约
test_frontend_five_islands 31/31（含新增
test_fe11_buttons_steer_reset_wired，fe10 旧断言按本批真接
更新）、后端新测 test_fe11_computer_reset 2/2、回归
desktop-control 产品面+fe10 compact/undo 10/10；双端实拍
1440/390 各 7 张、22/22 零 pageerror
（shots-frontend-five11-20261219/verify_fe11_buttons.py，
文件名带 buttons；steer 顺序与重置组合顺序 stub adapter
验证，后端语义 pytest 核实不冒充）。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。待串行合并。

## 第十二批片A 七对象按钮剩余缺口（fe12/buttons-20261219，基线 836e2ff3）

对照 BUTTONS-CATALOG-LEDGER-20261218 七对象去重矩阵逐行复审
（adapter 导出面查 UI 调用、settings 岛禁用钮逐个核、后端路由逐项
核），剩余缺口分两档处置，不新增一级入口、工作台最新形态不回退。

已接通（island+adapter 单通道，后端零改动）：

- 导入 Bot（设置 Bot 组）：此前 live 禁用明示未接通、只有演示本机
  导入。现双模式同一文件入口；live 经 adapter createEmployee 逐个
  真落库到当前空间（company_id+space_id 双传，后端
  _resolve_company_space 门照旧，跨空间/不存在空间逐条失败报真因），
  同名（已有/文件内）跳过、单次上限 100、成功/跳过/失败计数
  toast 如实报；演示本机导入同口径去重并明示只存本机。导出格式
  name/role/desc/dept/avatar_id 不含密钥，头像非法/本体头像回落
  吉祥物家族 01。
- 管理设备（设置权限组）：此前禁用假钮；设备配对/绑定/撤销面
  本已在通用组 PairFold 真接。现钮跳既有面（通用组+配对折叠
  展开+滚动定位），不建第二设备页、不双写。
- 附件粘贴/拖放（A P0 附件族）：composer 输入框 paste/drop 文件
  经同一 bridge.onFiles 通道（宿主 adapter uploadFile 单通道、
  演示明示未上传），与附件钮同一 pendingAttach 权威；纯文本粘贴
  不拦截。
- 任务筛选/排序（B P1 任务族）：task island 状态筛选 chips
  （全部+台账七态）+排序（最新/最早/最近更新/按标题）；live 经
  adapter listTasks 真传后端 status/sort_by/sort_order 查询参数
  （Space 门不变、未知状态后端 400），演示本地筛选排序并保持
  本地明示；筛选空态明示「暂无此状态的任务」。
- 会话复制记录（A P1 会话族）：会话详情「复制记录」经
  navigator.clipboard 复制本会话文本，成功/失败（浏览器拒绝/
  环境不支持）如实上屏，不冒充已复制。

登记不造假（触发条件）：

- 深色：形态/视觉定版变更，Hughes 批准后令牌化立项（fe11 登记
  不变）；设置岛继续明示未接通禁用。
- English：全量 i18n 立项（文案抽取+语言包+双端逐面回归）后
  接入，不做按钮级半翻译；继续禁用明示。
- Teach 录制（Grok/Rakazo）：后端无录制/回放契约，触发=
  录制契约落地（事件采集+Routines 转化）后接入。
- 聊天 retry-last：provider 无重试契约，undo+重发是破坏性复合
  （重发失败即丢上一轮），不冒充重试；触发=后端 retry 路由
  （原子撤回+重发）落地。任务重试已有真钮不受影响。
- 左栏分组/显示更多：部门分组+隐藏显示已在；全量渲染无分页，
  触发=员工数规模实测卡顿（数百级）后做虚拟列表/显示更多，
  不预先改左栏形态。
- 插件/技能市场（C P2）、皮肤/人格切换（C P3）、云电脑/购买
  （D 不做）：矩阵原分级不变。

| 指标 | 基线 836e2ff3 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 881,757 | 885,033 | 导入/设备跳转/任务筛选宿主接线 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体；粘贴/拖放在 island 内自清理 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS 复用既有类 |
| 双入口 md5 | a6abd0b3 | 5b9e3a0a | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 337,990B（node_modules 借 fe11-buttons 树）、sync 双入口
md5 相等；契约直跑 test_frontend_five_islands 33/33（含新增
test_fe12_buttons_gaps_wired）；后端零改动，导入 Space 门走既有
create_bot/_resolve_company_space 路由（既有负测
tests/company_space/test_space_filter_realfix2.py 等登记，本机无
fastapi 未复跑，不冒充）；双端实拍 1440/390 各 8 张 30/30 零
pageerror（shots-frontend-five12-20261219/verify_fe12_buttons.py，
文件名带 buttons；真路径创建/粘贴拖放/导入去重/设备跳转/任务
筛选 + 会话复制 harness + live 导入 stub adapter 核 Space 传参
与失败计数，不冒充真后端）。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第十三批片A Teach/retry-last/左栏显示更多（fe13/teach-retry-20261219，基线 e6efc348）

实查纠正第十二批登记：Teach 后端并非无契约——/v1/teach 全链已
挂载（录制会话→事件→草案→确认成例程、首跑必审、键入脱敏，
src/gateway/teach.py + src/tasks/teach.py，既有测试
tests/tasks/test_teach_mode.py），缺的是前端入口与桌面录制事件源
（EXEC record_hook 的 Windows 真机输入钩子未落地）。三项处置：

- Teach 真接（草案待审链）：adapter listTeachDrafts/
  confirmTeachDraft/discardTeachDraft 单通道，设置 Bot 组提醒/例程
  卡内二级「示教草案」区（步骤/风险上屏、确认成例程每天 09:00
  首跑必审、丢弃二次确认、空/错/原型诚实态）；确认带当前 Space
  归属，后端补 space_id 经 routines 同一 _validated_space_id 校验
  （成员门、跨 Space/不存在中性 404、绝不静默全局），负测
  tests/test_fe13_teach_confirm_space.py 3/3。录制本身不造假钮：
  UI 明示录制需桌面示教录制产生，触发=真机输入钩子落地后接
  开始/停止录制。
- 聊天 retry-last 真接（非破坏语义）：provider 无原地重试契约、
  undo+重发破坏性不冒充；composer「↻ 重发上一条」保留原轮，以
  同一文字经同一 adapter chatStream 新发一轮（新 requestId、
  附件不随重发，title 明示），发送中不显示（排队/改向覆盖）。
- 左栏显示更多真接：此前全量渲染无截断（roster island 全 map）；
  窗口化单权威在 roster island（首屏 80 行 + 显示更多每次 +80，
  搜索/空间切换重置、选中员工恒在窗口内），宿主快照不变、
  左栏形态不变。150 员工实拍验证 80→150。

| 指标 | 基线 e6efc348 | 本片 | 说明 |
|---|---|---|---|
| 作者源字节 | 887,984 | 892,853 | adapter/宿主 Teach+retry 接线 |
| innerHTML / data-act（作者源） | 0 / 0 | 0 / 0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS 复用既有类 |
| 双入口 md5 | 22adf405 | 5cdbd3dd | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 340,210B（node_modules 借 fe11-buttons 树，提交前已摘）、
sync 双入口 md5 相等；契约+后端直跑 52 过（islands 契约 34 含
test_fe13_teach_retry_roster_wired、Teach Space 负测 3、既有
teach_mode/redaction 15，fwire venv）；双端实拍 1440/390 各 6 张
20/20 零 pageerror（shots-frontend-five13-20261219/
verify_fe13_teach.py，文件名带 teach；左栏 150 窗口化真路径、
示教草案确认/丢弃与 retry 重发 stub adapter 核传参/原轮保留，
不冒充真后端）。未动固定名/staging/releases/latest，未正式
发布，enterprise/ee 未碰。待串行合并。剩余：Teach 录制钩子
（真机输入）、深色待 Hughes 批准、English 待 i18n 立项。

## 第十四批片A 按钮剩余真接/诚实态深查（fe14/buttons-20261219，基线 f1e2d792）

对照七对象去重矩阵与第十三批剩余逐行深查 islands 作者源 + ui2
host 全部 disabled/未接通/假钮/死钮/TODO：TODO/FIXME 0，硬
disabled 仅菜单无空间提示、原型配对、English 三处诚实态。真缺口
三项真接（adapter 单通道、不新增一级入口、零新 CSS）：

1. 自定义 Bot 头像：后端 POST/GET/DELETE
   /v1/workbench/bots/{id}/avatar（Space 可见门、魔数+2MB）已
   存在，前端 mapBot 恒 null 无入口。资料编辑岛上传/删除钮经
   bridge→adapter uploadBotAvatar/deleteBotAvatar（带员工自身
   space_id）；live 显示经 botAvatarUrl 带鉴权 blob 水合
   （hasCustomAvatar 标记、自定义优先于吉祥物家族并明示、保存
   不丢显示），原型本地 dataURL 明示。
2. 例行分享/导入：后端 GET /v1/routines/{id}/share（无密钥/
   owner/space）+ POST /v1/routines/import-share 已存在无 UI。
   工作页定时任务每条「分享导出」（剪贴板、prompt 兜底）+
   导入卡粘贴 JSON；导入补后端 space_id（RoutineImportShareRequest
   新增字段经 create 同一 _validated_space_id 成员门，跨 Space/
   不存在中性 404 绝不静默全局，负测
   tests/test_fe14_routine_share_space.py 3/3）。
3. 陈旧诚实文案修：连接岛订阅「本模块未接通」与 live 官方授权
   矛盾改 live 条件文案；资料终端类「(未接通)」改「(后端开关
   控制)」；设置「仍未做」清单删已做的保险库卡/联系人/条目
   编辑、例行分享/导入、OAuth 回跳页内完成。

登记不造假（触发条件）：深色（Hughes 批准后令牌化）、English
（全量 i18n 立项）、Teach 录制钩子（真机输入落地，草案待审链
已真接不造录制钮）、E6 本机
偏好/桌面下载外链（无后端契约）、市场/皮肤 C 级、云电脑 D 级、
技能「暂未开放」为后端 available 真值、补材料 live 已真接原型
明示。

| 计数 | 基线 f1e2d792 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 896,010B | 901,371B | 头像/分享导入宿主接线 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 5c36cb1e | 921a69d1 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules bundle
341,602B（node_modules 借 fe11-buttons 树，提交前已摘）、sync
双入口 md5 相等；pytest islands+fe14 后端负测+routines Space
40 过（fwire venv）；双端实拍 1440/390 各 6 张 16/16 零
pageerror（shots-frontend-five14-20261219/verify_fe14_buttons.py，
文件名带 buttons；demo 头像上传/删除真路径、live stub 分享/
导入核传参带 space_id，不冒充真后端）。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。待串行合并。
剩余：深色待 Hughes 批准、English 待 i18n、Teach 录制钩子待
真机、console 步1/3-6/8 治理串行（他片）。

## 第十五批片A（fe15/lock-20261219）设锁密码专门流程真接

后端契约实有（ops A5 锁 PBKDF2 哈希+owner 门+423），缺口补齐：
未设密码拒锁（防锁死，旧 UI 锁定钮可永久锁死）、改密验当前、
新增 clear-password（验当前、锁定中 423 不可绕）、unlock 5 败
冷却 60 秒落盘计数、结构化中文错误码。前端设置岛同卡：操作台
锁行（状态真读/锁定/解锁）+设锁密码行（当前/新/确认三密钥框、
设锁/改密码、解除锁密码双确认），adapter 单通道、密钥瞬态清、
零新入口零新 CSS，登记文案退役。计数 innerHTML0/data-act0/
addEventListener1/!important0；typecheck 干净、build:islands 52
modules bundle 341,950B、sync 双入口 md5 1b0c92ab 相等；pytest
fe15+islands+s34 67 过（负测先红 10 败）；双端实拍 1440/390
各 6 张 22/22 零 pageerror（shots-frontend-five15-20261219/
verify_fe15_lock.py，文件名带 lock，live stub 状态机+后端
pytest 核契约）。剩余登记：深色待 Hughes 批准、English 待
i18n、Teach 录制钩子待真机、console 治理串行（他片）。

## 第十六批片A（fe16/buttons-20261219）按钮剩余深查真接

深查：islands 作者源 + ui2 host 全量 disabled/未接通/TODO/诚实态
（TODO/FIXME 0；硬 disabled 仅菜单无空间空态、原型配对、English）；
adapter 399 键逐项外部调用计数，零外部调用 52（含嵌套
gatewayReconnect 属性、apiBase/jarvisBotId 属性、enc/needId 助手），
真零调用函数约 44 分类如下。

真缺口真接 3 项（adapter 单通道、不新增一级入口、零新 CSS）：
1. 提醒编辑：后端 PATCH /v1/reminders/{id}（Space 可见门、已响/
   已取消 409、说不清 422）+ adapter updateReminder 已有，UI 只有
   删除。提醒行「编辑」重说一遍（与创建同一解析器）保存修改。
2. 文件三库合并搜索：后端 GET /v1/files/search-all（工作区文件+
   知识库+企业知识库，Space 成员门非成员 404、逐库 sources 状态）
   + adapter searchAllFiles 已有，文件卡只有工作区文件名搜索。
   新增「三库搜索」钮；非工作区命中只显库名+摘要，不冒充可预览
   下载；逐库状态如实显示（没查成≠没结果）。
3. 技能审计记录：后端 GET /v1/skills/{id}/audit（human 门）+
   adapter skillAudit 已有，技能详情只有启停/测试。详情弹窗
   「审计记录」真读最近 20 条，演示模式明示无记录可读。
后端 Space 负测 tests/test_fe16_buttons_space.py 3/3（提醒跨
Space 编辑中性 404 零副作用、三库搜索自报他 Space/假 Space 404、
技能审计无令牌 401/403）。

adapter 零调用登记（不造假、不新增一级入口）：
- 重复通道（既有真接面已覆盖同一后端能力，不双写）：
  observeBot/takeoverBot/releaseBot（opsObserve/opsTakeover/
  opsRelease 已接）、backupList（opsBackupList）、
  skillLibraryCatalog（skillLibrary 同端点）、usageByTask
  （usage summary by_task 已显）、createSupportTicket/
  getSupportTicket（submitFeedback 建单+列表/关闭已接）、
  searchBots/searchSessions（globalSearch 已接）、desktopStatus/
  desktopSessionControl/startDesktopSession/desktopScreenUrl/
  browserScreenUrl（computerSummary/desktopOpen 等已接）、
  skillBindings（listSkillBindings）、testConnection/
  defaultAvatarId/updateAccountSettings/listSubscriptionPresets/
  connectAvatarSSE（内部已用或既有面覆盖）。
- 无既有入口面（新增一级入口属产品决策，登记待立项）：
  checkMemberEmail（无成员邀请 UI）、identityPrincipals/
  identityPermissions、knowledgeEnterpriseStatus/
  listEnterpriseDocuments/expiringEnterpriseDocuments、
  listMemoryDecisions、opsInbox、setOpsBalanceAlert、
  opsLedgerDrilldown、replaceHostAllowlist、dashboardAnalytics、
  readyCheck、evaluatePermission、avatarSnapshot、toolWhitelist、
  skillLibraryCategories/skillLibraryUsage、routinesSummary。
登记不造假：深色（Hughes 批准形态变更后令牌化）、English
（全量 i18n 立项）、Teach 录制钩子（真机输入落地，草案待审链
已真接不造录制钮）、E6 本机偏好/桌面下载外链（无后端契约）、
市场/皮肤 C 级、云电脑 D 级、技能「暂未开放」为后端 available
真值。

| 计数 | 基线 f4f9e223 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 909,573B | 912,985B | 提醒编辑/三库搜索/技能审计宿主接线 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | b9fbdd0e | cb68aa4d | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules bundle
343,134B（node_modules 借 fe11-buttons 树，提交前已摘）、sync
双入口 md5 相等；pytest islands 36 + fe16 后端负测 3 过；
双端实拍见 JOURNAL-fe16-buttons。未动固定名/staging/releases/
latest，未正式发布，enterprise/ee 未碰。待串行合并。
剩余：深色待 Hughes 批准、English 待 i18n、Teach 录制钩子待
真机、console 步1/3-6/8 治理串行（他片）。

## 第十七批片A（fe17/buttons-20261219）按钮剩余深查真接

深查：adapter 顶层 389 键逐项外部调用计数，零外部调用 44。
逐项复核发现合并丢失真缺口：global15/c opsInbox +
setOpsBalanceAlert、global16/c knowledgeEnterpriseStatus 岛面
已合入（设置岛「操作台待办/企业知识库」行、余额告警输入），
但宿主接线在后续合并中丢失——opsSnapshot 未供 inbox/kb
字段（行渲染为空）、ops-balance 动作无 handler（钮无响应）；
另 _draftRender 定义丢失致技能页 live 草稿加载 pageerror。

真接 4 项（adapter 单通道、不新增一级入口、零新 CSS）：
1. 恢复 opsInbox 宿主：设置通用组操作台待办只读计数
   （工作流/审批门/试用监督，owner 门/锁 423 诚实分档）。
2. 恢复 knowledgeEnterpriseStatus 宿主：企业知识库只读计数，
   adapter 可选 space_id 带当前空间提示，后端成员门
   非成员中性 404，行内明示当前空间/全部可见口径。
3. 恢复 ops-balance handler：经 setOpsBalanceAlert 写余额
   告警（供应商+上限/比例校验、二次确认、只告警不自动充值，
   owner/锁门后端裁定）。
4. 新真接 skillLibraryCategories + skillLibraryUsage：技能页
   「技能库分类与用量」钮真读分类计数与运行时审计用量
   （human 门），演示模式明示无数据可读。
另恢复 _draftRender 定义（技能岛 render 单权威），技能页
live 草稿加载零 pageerror。
后端负测 tests/test_fe17_buttons_space.py 3/3（ops 待办/余额
非 owner 403 零副作用、企业状态自报他 Space/假 Space 404、
技能库分类/用量无令牌 401/403）；global15/16 契约随恢复
转绿（global16 断言更新为带空间提示口径）。

adapter 零调用余 39 登记（不造假、不新增一级入口）：
- 重复通道：observeBot/takeoverBot/releaseBot、backupList、
  skillLibraryCatalog、usageByTask、createSupportTicket/
  getSupportTicket、searchBots/searchSessions、desktopStatus/
  desktopSessionControl/startDesktopSession/desktopScreenUrl/
  browserScreenUrl、skillBindings、testConnection/
  defaultAvatarId/updateAccountSettings/listSubscriptionPresets/
  connectAvatarSSE（既有真接面已覆盖或内部已用）。
- 无既有入口面：checkMemberEmail、identityPrincipals/
  identityPermissions、listEnterpriseDocuments/
  expiringEnterpriseDocuments、listMemoryDecisions、
  opsLedgerDrilldown、replaceHostAllowlist、dashboardAnalytics、
  readyCheck、evaluatePermission、avatarSnapshot、toolWhitelist、
  routinesSummary。
- 内部助手/属性：apiBase、jarvisBotId、enc、needId。
登记不造假：深色（Hughes 批准形态变更）、English（全量
i18n 立项）、Teach 录制钩子（真机输入落地）。

| 计数 | 基线 37ebf7b9 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 912,985B | 918,333B | 恢复三接线+技能库统计+_draftRender |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 4e4b4518 | e1272984 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 343,696B（node_modules 借主树，提交前已摘）、sync
双入口 md5 相等；pytest islands+fe17 负测+global15/16
46 过（首跑 45 过 1 败为 global16 旧断言口径，更新后单跑过）；
双端实拍 1440/390 各 5 张 14/14 零 pageerror
（shots-frontend-five17-20261219/verify_fe17_buttons.py，
文件名带 buttons）。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。
剩余：深色待 Hughes 批准、English 待 i18n、Teach 录制钩子
待真机、console 步1/3-6/8 治理串行（他片）。

## 第十八批片A（fe18/buttons-20261219）防合并丢失全量核对+按钮真接

防合并丢失全量核对（fe17 global15/16 宿主接线丢失、
_draftRender 定义丢失教训）：adapter 顶层 389 键唯一无重复，
宿主消费面四路交叉——岛动作串→宿主（settings p35e/f 90 kind
+toggle 类全在位）、岛 Bridge 方法→宿主、快照接口字段 270→
宿主（computer status 后端供、profile/connect 岛内态）、宿主
未定义裸调用（无定义丢失类）；ops 行逐行验渲染+handler：
inbox/kb/ledger/skillRun/fleet/daily 等快照字段+opsLoad 加载
+opsAction handler+ops-balance 全在位，无新合并丢失。静态
守卫 tests/test_fe18_buttons_space.py 钉住 ops 行接线单定义，
防未来合并再丢。

adapter 零外部调用 39 逐项复核（opsLedgerDrilldown 已被
global17/18 接上、standalone 新增未用，净 39），真缺口 3 项
真接（不新增一级入口、零新 CSS）：
1. expiringEnterpriseDocuments：企业知识库行「看临期文档」钮，
   adapter 补可选 space_id 带当前空间，后端成员门非成员中性
   404，临期名单标题/到期日上屏（前 5 篇）。
2. toolWhitelist：p35f 治理认领/工具名单行原只有授予/撤销，
   补「查工具名单」只读真读（显式/默认策略明示，owner 门）。
3. routinesSummary：例行行补「例行汇总」（总数/启用/自动
   暂停/近24h失败，后端按空间过滤）。
零调用 39→36。余 36 登记：重复通道 observe/takeover/
releaseBot、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl/desktopStatus、
skillLibraryCatalog、skillBindings、backupList、create/
getSupportTicket、searchBots/searchSessions、testConnection、
defaultAvatarId、updateAccountSettings、listSubscriptionPresets、
connectAvatarSSE/avatarSnapshot、usageByTask；无既有入口面
checkMemberEmail（无邀请面）、listEnterpriseDocuments、
identityPrincipals/identityPermissions、listMemoryDecisions、
replaceHostAllowlist、dashboardAnalytics、readyCheck、
evaluatePermission；内部助手/属性 standalone/apiBase/
jarvisBotId/enc/needId。登记不造假：深色（Hughes 批准形态
变更）、English（全量 i18n 立项）、Teach 录制钩子（真机）。

| 计数 | 基线 67e229ef | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 921,660B | 923,603B | 三真接宿主+岛钮 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | a8a9a2e0 | 18728bf7 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 344,103B、sync 双入口 md5 相等；pytest 与双端实拍见
JOURNAL-fe18-buttons。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第十九批片A（fe19/buttons-20261219）防合并丢失全量核对+按钮真接

防合并丢失全量核对（fe17 global15/16 宿主接线丢失、
_draftRender 定义丢失教训）：adapter 顶层 389 键唯一无重复，
宿主消费面四路交叉——岛动作串 80 + settings p35e/f 99 kind
（claims/memoryInfo/verItems 为宿主对象键误报）、岛 Bridge
方法（terminal 岛内桥误报）、快照接口字段（computer status
后端供、profile/connect 岛内态）、宿主未定义裸调用（CSS/
注释/守卫变量误报，无定义丢失类）；ops 行逐行验渲染+
handler：subsystems/scheduler/tracing/logs/egress/identity/
plugins/fleet(+routing)/daily(+ranking)/inbox/kb/ledger/
skillRun/routineRun 快照+opsLoad 加载+opsAction handler+
ops-balance 全在位，无新合并丢失，fe18 守卫复跑在位。
零调用口径修正：真 A/JarvisAdapter 调用口径 37（fe18 余 36
+ pushUnsubscribe——此前 window.pushUnsubscribe 同名赋值
误报已用，实为 unregisterPushSubscription 重复通道）。

adapter 零调用 37 逐项复核，真缺口 3 项真接（不新增一级
入口、零新 CSS）：
1. listEnterpriseDocuments：企业知识库行「看文档名单」钮，
   adapter 补 opts.spaceId 带当前空间，后端成员门非成员中性
   404，文档标题上屏（前 5 篇）。
2. identityPrincipals：身份账本行原只有汇总计数，补「看身份
   名单」只读真读（kind:principal 前 5，后端 human 门+账号
   作用域收敛）。
3. listMemoryDecisions：记忆行文案称决定已接实未接，补
   「记忆决定」钮，adapter 补可选 spaceId 带当前空间，后端
   成员门非成员中性 404，触发条件上屏（前 3 条）。
零调用 37→34。余 34 登记：重复通道 observe/takeover/
releaseBot、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl/desktopStatus、
skillLibraryCatalog、skillBindings、backupList、create/
getSupportTicket、searchBots/searchSessions、testConnection、
defaultAvatarId、updateAccountSettings、listSubscriptionPresets、
connectAvatarSSE/avatarSnapshot、usageByTask、pushUnsubscribe；
无既有入口面 checkMemberEmail（无邀请面）、
identityPermissions、replaceHostAllowlist、dashboardAnalytics、
readyCheck、evaluatePermission；内部助手/属性 standalone/
apiBase/jarvisBotId/enc/needId。登记不造假：深色（Hughes
批准形态变更）、English（全量 i18n 立项）、Teach 录制钩子
（真机）。

| 计数 | 基线 11f7eb38 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 924,571B | 926,509B | 三真接宿主+岛钮 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 6a37d33d | a0126cf7 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 344,457B、sync 双入口 md5 相等；pytest 与双端实拍见
JOURNAL-fe19-buttons。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第二十批片A（fe20/buttons-20261219）防合并丢失全量核对+按钮真接

防合并丢失全量核对（fe17 global15/16 宿主接线丢失、
_draftRender 定义丢失教训）：adapter 顶层 389 键唯一无重复，
宿主真调用 356 键、零调用 33（fe19 余 34 减
dashboardAnalytics——global21 已真接审计趋势行：单调用
A.dashboardAnalytics + opsSt.auditTrend + 快照 auditTrend 字段 +
岛审计趋势行全在位，新面探针无丢失）；宿主消费面四路交叉——
岛 Bridge 方法 171（terminal 岛内桥 onStart/onSubmit/onExecute
误报）、岛动作串 + settings p35 btn 三元组 56 kind 全在宿主、
快照接口字段全供（ops 字段 26/26）、宿主未定义裸调用 62
候选全 CSS/注释/方法简写/守卫变量误报，无定义丢失类；ops 行
逐行验渲染 + handler：health/subsystems/scheduler/tracing/
logs/egress/identity/plugins/fleet/daily/inbox/kb/ledger/
skillRun/routineRun/auditTrend 快照 + opsLoad 加载 + opsAction
handler 全在位，无新合并丢失，fe18/fe19 守卫复跑在位。

adapter 零调用 33 逐项复核，真缺口 3 项真接（不新增一级
入口、零新 CSS）：
1. identityPermissions：身份账本行原有汇总 + 身份名单，补
   「看权限名单」只读真读（principal → permission 前 5，后端
   human 门 + 账号作用域收敛）。
2. readyCheck：系统健康行补「就绪检查」，/v1/ready 公开脱敏
   探针；降级 503 带体时宿主如实呈现未就绪项，不误报读取
   失败。
3. desktopStatus：ops 补「电脑操控」行「看会话状态」，全局
   会话/桌面锁状态只读真读（后端 owner 门，非 owner 403）。
零调用 33→30。余 30 登记：重复/内部通道 observe/takeover/
releaseBot、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl、skillLibraryCatalog、
skillBindings、backupList、create/getSupportTicket（p35e 反馈
与支持已接；注后端 support 路由无鉴权门，登记不扩面）、
searchBots/searchSessions、testConnection、defaultAvatarId、
updateAccountSettings、listSubscriptionPresets、
connectAvatarSSE/avatarSnapshot、usageByTask、pushUnsubscribe；
无既有入口面 checkMemberEmail（无邀请面）、
evaluatePermission（无评估表单面）、replaceHostAllowlist
（整表替换与 add/delete/rollback 重复且危险）；内部助手/属性
standalone/apiBase/jarvisBotId/enc/needId。登记不造假：深色
（Hughes 批准形态变更）、English（全量 i18n 立项）、Teach
录制钩子（真机）。

| 计数 | 基线 d5bf2a51 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 928,333B | 930,932B | 三真接宿主 + 岛钮 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 66ddded0 | dde960a5 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 52 modules
bundle 345,016B、sync 双入口 md5 相等；pytest 与双端实拍见
JOURNAL-fe20-buttons。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第二十一批片A fe21/buttons（基线 e0f92222）

防合并丢失全量核对：adapter 391 键（fe20 的 389 + mcporg
listMcpPresets/installMcpPreset 且已调用）唯一无重复，宿主真调用
361、零调用 30 与 fe20 登记逐项一致；岛 bridge/ops 钮 act/p35
三元组 56 kind/ops 快照字段 69 全供/ops 行渲染+opsLoad+handler
全在位，宿主裸调用无未定义。mcporg 新面探针：预设单加载+
presets/presetsErr 快照+skills 岛预设卡+onMcpPresetInstall
handler 全在位。global22 新面探针：memDecision ops 行不在位系
有意去重（fe19 记忆卡「记忆决定」钮单消费 listMemoryDecisions
带 space_id，test_global22_frontend_consume 钉双不在位），非
丢失。真缺口 2 项真接（既有 p35 面，不新增一级入口、零新 CSS、
adapter 单通道）：
1. getSupportTicket：反馈卡工单行补「看详情」（含已关闭工单），
   详情状态/分类/正文真读（support 路由 human 门挂载，无令牌
   拒绝不泄露；fe20「无鉴权门」登记已过时）。
2. updateAccountSettings：账号设置面补每日摘要/成本路由开关
   （读当前状态取反 PUT /v1/a2a/settings，本人作用域，他人
   不受影响）；顺带修陈旧文案「本机选择尚未自动同步」。
零调用 30→28。余 28 登记：重复/内部通道 observe/takeover/
releaseBot、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl、skillLibraryCatalog、
skillBindings、backupList、createSupportTicket（submitFeedback
同 store）、searchBots/searchSessions（globalSearch/
searchChatSessions 已接）、testConnection、defaultAvatarId、
listSubscriptionPresets、connectAvatarSSE/avatarSnapshot、
usageByTask（usageSummary space 口径 by_task 已渲染）、
pushUnsubscribe；无既有入口面 checkMemberEmail（无邀请面）、
evaluatePermission（分类法表单面未上屏）、replaceHostAllowlist
（整表替换与 add/delete/rollback 重复且危险）；内部助手/属性
standalone/apiBase/jarvisBotId/enc/needId。登记不造假：深色
（待 Hughes 批准）、English（待 i18n 立项）、Teach 录制钩子
（待真机）。

| 计数 | 基线 e0f92222 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 924,992B | 925,952B | 两真接宿主 + 岛钮 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 91b36ae3 | 0b60c61d | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 350,519B、sync 双入口 md5 相等；pytest 与双端实拍见
JOURNAL-fe21-buttons。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第二十二批片A fe22/buttons（基线 641a3526）

防合并丢失全量核对：adapter 391 键唯一无重复，宿主真调用
363、零调用 28 与 fe21 登记逐项一致；岛 bridge.on* 175（宿主
未定义仅 terminal onStart/onSubmit/onExecute 岛内桥）、ops 行
31 行渲染 + 21 btn act handler + ops 快照字段 74/74 全供、p35
三元组 90 kind handler/load 键全在位。fe21 新面探针：
getSupportTicket 宿主调用 1/tickets-detail 1/岛「看详情」1，
updateAccountSettings 调用 2/digest+cost kind 各 1/岛开关各 1；
mcporg 预设单加载+安装各 1，global22 记忆决定单消费
（A.listMemoryDecisions 带 space 1 处、memDecision 0）。
真缺口 2 项真接（既有 p35e 设置面，不新增一级入口、零新 CSS、
adapter 单通道）：
1. evaluatePermission：权限试算行（员工编号+类别+动作），
   create_request=false 只读判定不建审批单；后端
   require_agent_read，成员仅自己员工、跨账号中性 404、
   无令牌拒绝不泄露判定。
2. checkMemberEmail：成员邮箱检查行（当前空间+邮箱+允许域名），
   拼写建议/域名匹配只建议不阻断；后端 visible-company 门，
   跨账号/Space 中性 404、无令牌拒绝。
零调用 28→26。余 26 登记：重复/内部通道 observeBot/
takeoverBot/releaseBot、desktopSessionControl/
startDesktopSession/desktopScreenUrl/browserScreenUrl、
skillLibraryCatalog（=skillLibrary 同端点）、skillBindings
（listSkillBindings 已接）、backupList（=opsBackupList）、
createSupportTicket（submitFeedback 同 store）、searchBots/
searchSessions（globalSearch/searchChatSessions 已接）、
testConnection（testProviderConn 内部实现）、defaultAvatarId、
listSubscriptionPresets（loadModelHub presets 已加载）、
connectAvatarSSE/avatarSnapshot（avatarStream 快照对齐）、
usageByTask（usageSummary by_task 已渲染）、pushUnsubscribe
（=unregisterPushSubscription）；危险重复
replaceHostAllowlist；内部助手/属性 standalone/apiBase/
jarvisBotId/enc/needId。登记不造假：深色（待 Hughes 批准）、
English（待 i18n 立项）、Teach 录制钩子（待真机）。

| 计数 | 基线 641a3526 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 925,952B | 927,727B | 两真接宿主 + 岛行 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 0b60c61d | 9625da8e | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 350,866B、sync 双入口 md5 相等；pytest 与双端实拍见
JOURNAL-fe22-buttons。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。待串行合并。

## 第二十三批片A fe23/buttons（基线 91d5e32a）

防合并丢失全量核对：基线 adapter 395 键唯一无重复（fe22 的
391 + 合并后新增 disposeApprovalCard/endChatSession/
opsEvolution/opsLearningStats 4 键全宿主真调用），宿主真调用
369（调用 364 + 属性 5）、零调用 26 与 fe22 登记逐项全同，
无新丢失；fe22 两真接探针 evaluatePermission/
checkMemberEmail 各 1 在位。
真缺口 2 项真接（不新增一级入口、零新 CSS、adapter 单通道）：
1. usageByTask：用量岛只渲 summary by_task 前 10，
   /v1/usage/by-task 全量（limit50、total/has_more、天数+
   当前 Space 成员门）无面；接既有 p35e 设置面「按任务用量」
   行（用量只在设置），未定价费用行标未知不按 0 元。
   后端跨账号/不存在 Space 中性 404、无令牌拒绝。
2. testConnection：宿主 testProvider 经 testProviderConn
   包装丢 space_id（供应商按当前 Space 列表，Space 隔离
   供应商被测错域）且读 r.is_mock 与 adapter 返回 isMock
   不符；改宿主直调 testConnection(id, curSpaceId())、
   isMock 对版，死包装函数+键整删不留重叠。
零调用 26→24，键 395→394。余 24 登记：重复/内部通道
observeBot/takeoverBot/releaseBot（opsObserve/opsTakeover/
opsRelease 已接）、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl（desktopAct/desktopOpen/
desktopScreen/browserScreen 已接）、skillLibraryCatalog
（=skillLibrary 同端点）、skillBindings（listSkillBindings
已接、技能岛 usedBy 已渲）、backupList（=opsBackupList）、
createSupportTicket（submitFeedback 同端点同体）、searchBots/
searchSessions（globalSearch/searchChatSessions 已接）、
defaultAvatarId（mapBot 内部回退）、listSubscriptionPresets
（loadModelHub presets 已加载）、connectAvatarSSE/
avatarSnapshot（avatarStream 快照对齐）、pushUnsubscribe
（=unregisterPushSubscription）；危险重复
replaceHostAllowlist；内部助手/属性 standalone/apiBase/
jarvisBotId/enc/needId。登记不造假：深色（待 Hughes 批准）、
English（待 i18n 立项）、Teach 录制钩子（待真机）。

| 计数 | 基线 91d5e32a | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 941,405B | 942,121B | 两真接宿主 + 岛行 - 死包装 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 38bd953e | 3c785caf | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 354,456B、sync 双入口 md5 相等；pytest 见
JOURNAL-frontend-five-fusion fe23 片A条。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。
待串行合并。

## 第二十四批片A fe24/buttons（基线 79de371e）

防合并丢失全量核对：基线 adapter 395 键唯一无重复（fe23 的
394 + v3d 合并新增 ocrStatus 宿主真调用），宿主真调用
371（调用 366 + 属性 5）、零调用 24 与 fe23 登记逐项全同，
无新丢失；fe23 两探针 usageByTask/testConnection 各 1 在位。
真缺口 2 项真接（不新增一级入口、零新 CSS、adapter 单通道）：
1. skillBindings：绑定面只有按员工查（listSkillBindings），
   按技能查 GET /v1/skills/{id}/bindings（human 门、技能
   不存在 404）无面；接既有 p35f 技能行「查技能绑定」，
   复用单一 bindings 列表。
2. avatarSnapshot：一次性 GET /v1/avatar-state/snapshot
   （账号子树可见性、看不见当不存在）无面，此前只消费 SSE
   流；接既有 p35e 设置面「看状态快照」，无真实事件如实
   离线不冒充待命。
四精确重复死包装整删（canonical 单通道在位）：
skillLibraryCatalog（=skillLibrary）、backupList
（=opsBackupList）、createSupportTicket（与 submitFeedback
同 handler）、adapter pushUnsubscribe
（=unregisterPushSubscription，宿主 pushUnsubscribe() 保留）；
pages35 登记表同步（B 33→32、C 68→66，harness 改走
canonical）。另修 v3d SW 注册 load 监听致作者源 listener
1→2（9 测基线即败）：改立即注册（注册串/strip 形状不变），
build:sw 重建 precache 修订；islands 文件清单补 sw.ts/
sw-push.ts 登记。
零调用 24→18，键 395→391。余 18 登记：重复/内部通道
observeBot/takeoverBot/releaseBot（opsObserve/opsTakeover/
opsRelease 已接）、desktopSessionControl/startDesktopSession/
desktopScreenUrl/browserScreenUrl（desktopAct/desktopOpen/
desktopScreen/browserScreen 已接）、searchBots/searchSessions
（globalSearch 内部 + searchChatSessions 已接）、
defaultAvatarId（mapBot 内部回退）、listSubscriptionPresets
（loadModelHub presets 已加载）、connectAvatarSSE
（avatarStream 快照对齐）；危险重复 replaceHostAllowlist；
内部助手/属性 standalone/apiBase/jarvisBotId/enc/needId。
登记不造假：深色（待 Hughes 批准）、English（待 i18n
立项）、Teach 录制钩子（待真机）。

| 计数 | 基线 79de371e | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 943,811B | 944,272B | 两真接宿主 + 岛行 - 四死包装 - SW 监听 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 2 | 1 | on 本体，SW 改立即注册 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 72d659d2 | 37f5f419 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 354,697B、build:sw 重建、sync 双入口 md5 相等；
pytest 见 JOURNAL-frontend-five-fusion fe24 片A条。未动
固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。待串行合并。
## modelset 分片B 连接模型单通道+设置页审计（2026-12-19，基线 integration 681ca196）

连接模型页审计：前端只消费 /api/v2/model-hub/*，旧 model_config
前端零消费（仅 session model_configured 标志）。真双消费在前端内：
mhSyncLive 无 Space 三请求（listProviders/listModelsAll/
getGlobalDefault）与 liveLoadModelHub 带 Space 复合读同写
providers/__mhGlobalPk 竞态；discover 两包装（无 Space 原始/
带 Space 映射）；putOwnershipB2/spaceQsB2 与单权威逐字重复。
处置：单通道 loadModelHub(当前 Space) 一次读齐供应商/模型/
全局默认+备用/订阅预设，live 层委托 mhSyncLive；删四旧包装+
两重复 helper（adapter 键 -4）。全局备用 fallback_model_pk
此前前端零消费，现逐模型设默认/设备用/清除备用真接（省略=
保持、null=清除，同后端 model_fields_set 语义；备用=默认
前端预检+后端拒绝双明示）。订阅 supported 状态进快照：后端
未提供入口明示「无可用应用 ID · 先用 API Key」，加载中明示
读取中，不再无条件「官方授权后自动回本页」。API Key 表单补
归属空间选择（与订阅/自定义订阅同形 SpaceSelect 复用），
创建请求带 spaceId/companyId。测试连接既有真探活不变
（testConnection 带当前 Space、verified 门、Mock 明示）。

设置页五组审计：通用/Bot/权限/保险库/用量全在 settings-island
结构化渲染（fe4），嵌套 usage/approval-tier/cards island，
dangerouslySetInnerHTML 0、组件内 style 0、手写 HTML 0；
Line/Fold/SetRow 为岛内小组件，与 profile/usage 的 Row/Line
形状不同（props 不同）不强并。全球成熟组件（Radix/shadcn 等）
逐面审：现行行/选择/折叠已结构化+a11y 标签齐，引入组件库
只换 DOM/类名（形态风险）+体积（现依赖仅 react/react-dom），
无真替换面，登记触发=形态批准后设计系统立项时再审，不硬塞。
真缺口修一处：Bot 组「默认模型」行此前只跳页不显真值，现显
后端全局默认/备用真名（未设置/原型未连接诚实明示）。零新
一级入口、零形态变化（同行文案、连接卡内模型行+chips）。

| 计数 | 基线 681ca196 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 945,852B | 947,058B | 单通道删旧 + 默认/备用/诚实态 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 2 | 2 | SW 注册基线（fe24 已修待合并） |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 2c2cf9ed | 36660442 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 355,469B、sync 双入口 md5 相等；pytest modelset 新测
3 + banner 3 + secret harness 2 + settings 组测过，islands
9 败为基线 listener2（fe24 已修未合并，非本批）。双端实拍
归分片C（本机 chromium WebGL 策略拦）。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。待串行合并。
staging/releases/latest，未正式发布，enterprise/ee 未碰。
待串行合并。

## selfdev-b 前端自研面清查（2026-12-19，基线 681ca196，分支 selfdev/b-20261219）

Hughes 令「不要自研先」：盘点 frontend/src/workbench + ui2-clean 作者源
仍自研面，逐面核五家/全球成熟实现。已锁依赖仅 react/react-dom。
真替换三面，全部走既有 JarvisFormat 单权威（Paperclip utils 移植面）
+ 平台 Intl（0 新增体积、输出逐字对版），删旧不留双实现：

| 面 | 旧自研 | 候选核查（体积实测 npm unpackedSize） | 处置 |
|---|---|---|---|
| 日期/时间 | fmtTime/now()/rtFmt 手搓 padStart 拼接；files 岛 toLocaleString() 无 locale | date-fns 4.4.0 MIT 10,902,084B；dayjs 1.11.23 MIT 681,693B；Intl.DateTimeFormat 0B | 真替换：JarvisFormat.formatTime/formatDateTime（缓存 formatter，h23/en-CA 输出与旧逐字同）；files 岛经 FilesBridge.formatDateTime（回收站时间统一为 YYYY-MM-DD HH:mm，不再随系统 locale/带秒） |
| 字节大小 | _fmtBytes + files sizeLabel + 散点 4 处（字节/KB/MB 三套口径） | pretty-bytes 7.2.0 MIT 25,102B（SI 十进制、kB 标签变）；bytes 3.1.2 MIT 12,270B（无空格）；Intl unit zh 输出 B/kB/MB 与现标签不符 | 真替换：JarvisFormat.formatBytes(n,compact) 单权威（Intl.NumberFormat 数字部 + 现标签保留）；删 _fmtBytes/sizeLabel 与散点；备份合计/技能 size_bytes 两处由恒 MB/恒 KB 统一为分级显示 |
| 数字 | num() 作者源与 model-usage 岛两处重复裸 toLocaleString | Intl.NumberFormat 缓存实例 0B | 真替换：JarvisFormat.formatNumber；岛经既有 UsageBridge 通道删本地 num |

登记保留（无合适成熟实现/无面，附证据与触发）：
相对时间无面（语音 m:ss 的 Intl.DurationFormat digital 输出 0:01:05
与现形态不符）；文本截断已 CSS text-overflow/line-clamp 原生、
高亮无渲染面；模糊搜索 Hermes 移植、剪贴板/文本方向/CSV Rakazo
移植、组织图 Paperclip 移植、金额/Token Paperclip 移植（Intl compact
标签 1.5K/1.5万 与现 1.5k 不符）；Markdown 为 Hermes 纯函数 +
转义优先安全子集，marked 18.4.2 MIT 716,346B + DOMPurify 3.5.1
MPL/Apache 1,641,942B 体积与 XSS 面不值，触发=需完整 CommonMark 面；
列表虚拟化现 roster 窗口化 80/批，@tanstack/react-virtual 3.15.4
MIT 67,275B 需滚动容器行高测量且无卡顿证据，触发=单列表 >500 行
实测卡顿；表单校验仅 required trim、URL 已原生构造器，zod 4.6.7
MIT 6,148,944B 无 schema 复杂度可替，触发=跨字段/异步校验面；
拖拽仅原生文件拖放、无排序面；图表/差异无面；React Flow/Monaco/
xterm/PixiJS/OpenBone 已测不采用（本表 600-604 行）不重做；
克隆/UUID 量级小且 foundation 为内联同步源，留地基批。
防撞未碰：连接模型/设置页（jcFmtDate 日期偏好、legacyDate、
settings-island）、前端24 adapter/console、V3-V10 收口行。

## fe-cmd 命令面板（2026-12-19，建议A分片1）

审计旧实现：modal-island 手写全局搜索（自写上下/回车/Esc、
无 combobox ARIA），宿主 collect 只搜内存 employees + state.chats
+ 硬编码设置/页面，无任务、不接后端（adapter.globalSearch 只在
设置页用）。选型：cmdk 1.1.1（MIT，npm 包内 LICENSE.md 核实）
实装后否决——Command.Dialog 挂载使 Radix focus-scope 的
MutationObserver 进 bundle，违反 ui2 地基不变量（sync 校验拦截
实证），且 bundle +62KB；kbar/headlessui/ariakit 依赖面更重。
改选 downshift 9.6.0 useCombobox（MIT，Copyright PayPal，包内
LICENSE 核实，零 UI 主张、无 MutationObserver）：键盘导航/
highlightedIndex/ARIA combobox-listbox-option/滚动跟随为其核心，
过滤排序归宿主+后端。真装入 command-palette-island，宿主
collect 合并本地员工/设置/页面与 adapter 单通道
globalSearch 后端命中（bots/对话 sessions/任务 tasks，任务经
listTasks 真台账按题过滤并入 globalSearch），回车直达员工对话/
工作任务/设置组/页面；后端部分失败如实出「部分后端搜索未返回」
不冒充。删旧：modal 手写搜索整删、内存聊天扫描删、index pick
删、.jc-gs-item.on 选中样式删（data-selected 唯一）。形态保护：
菜单工作/组织架构/连接模型/设置不变，用量只在设置，jc-gs
样式与入口钮/Ctrl+K 不变。计数作者源 innerHTML/data-act/
!important 0/0/0、listener 1；bundle +23,840B（downshift）。

## 第二十五批片A fe25/buttons（基线 2fb53738）

防合并丢失全量核对：基线 adapter 391 键唯一无重复，宿主
零调用 18 与 fe24 登记逐项全同，无新丢失；fe24 两探针
skillBindings/avatarSnapshot、fe23 usageByTask/testConnection、
fe22 evaluatePermission/checkMemberEmail 宿主调用在位。
零调用 18 逐项复核分类（无新增一级入口、零新 CSS；18 项
能力均已有真接 canonical 通道，无可诚实新接项，不造假钮）：
1. 精确重复/危险重复整删（函数+键，canonical 单通道在位）9 项：
   observeBot/takeoverBot/releaseBot（=opsObserve/opsTakeover/
   opsRelease 已接）、desktopSessionControl（=desktopAct）、
   startDesktopSession（desktopOpen 劣化重复：不带 space_id，
   接它会绕 Space 桌面门）、desktopScreenUrl/browserScreenUrl
   （=desktopScreen/browserScreen blob 通道）、connectAvatarSSE
   （avatarStream 转换包装，宿主直消费 avatarStream）、
   replaceHostAllowlist（整表 PUT 危险重复；add/delete/rollback
   带 confirm 为单通道）。mapDesktopSession 只供已删桌面双函数，
   一并整删。
2. 内部助手删键保函数（裸内部调用在位）8 项：searchBots/
   searchSessions（globalSearch 聚合）、defaultAvatarId
   （mapBot 回退）、listSubscriptionPresets（loadModelHub）、
   enc/needId（adapter 全域）、standalone/jarvisBotId
   （mode/listEmployees/sessionIdFor 内部状态）。
3. 保留登记 1 项：apiBase 只读诊断属性，loopback 安全测试
   （test_fullaccept_stability）消费；不为它造 UI。
钉名测试等强重定向：botconsole g1/h1 改钉 canonical 名 +
已删名不得回潮；mascot13 改钉单 avatarStream；pages35
登记 C 66→65、D 19→17，harness 改走 canonical
（globalSearch 形状、删整表 PUT 期望）。
零调用 18→1（仅 apiBase），键 391→374。
登记不造假：深色（待 Hughes 批准）、English（待 i18n
立项）、Teach 录制钩子（待真机）；botconsole g1 三测
（data-bc/模块12/员工资料页标记）在基线 2fb53738 即败、
本批未触该面，登记交视觉/console 面。

| 计数 | 基线 2fb53738 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 948,751B | 944,003B | -4,748，删重复通道+死键 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 1 | 1 | on 本体 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | fdf22f47 | ec2a851d | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 53 modules
bundle 354,790B（与基线同）重注入、sync 双入口 md5
相等；pytest 见 JOURNAL-frontend-five-fusion fe25 片A条。
未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。待串行合并。

## 第二十六批片A fe26/adapter（基线 6b75ecf2）

防合并丢失全量核对：基线 adapter 383 键唯一无重复，宿主
零调用恰 1（apiBase，与 fe25 登记同），无动态括号访问；
同后端面多包装全量复核（同方法+同字面端点分组 + 字面端点
重复计数 + 包装链）。处置（无新增一级入口、零新 CSS、
不造假钮）：
1. apiBase 删导出键保内部变量：唯一外部消费是 loopback
   安全测试，改钉 connect() 实际发出的 fetch URL（端到端
   更强），并断言 apiBase 不再导出。不为它造诊断 UI。
2. 精确重复整删（函数+键，宿主改走 canonical 单通道）19 项：
   govStatus/govEstop/govEstopClear（=governanceStatus/
   governanceEmergencyStop/Clear，急停 reason 保留 manual）、
   opsHealth（=systemHealth）、opsAbout（=aboutInfo）、
   opsBackupStatus/opsBackupRun（=backupStatus/backupRunNow）、
   opsDevices/opsPairCode/opsDeviceRevoke（=listPairedDevices/
   createPairingCode/revokePairedDevice）、generateVaultPassword
   （=vaultGeneratePassword）、whitelistGrant（=grantTool
   control_desktop）、artifactText（=readFileContent，宿主同
   字段映射）、listMemory（=listMemoryEntries）、deleteMemory
   （=deleteMemoryEntry，现带 space_id 门）、getTaskDetail
   （=getTask run_limit）、pushSubscribe（=registerPushSubscription
   带校验）、setPushEnabled（=pushSetEnabled，映射结果原未用）、
   pushTest（=sendPushTest 单映射通道）。
3. 剩余同字面组均为方法/后缀区分（同路径 GET/POST、
   /skills/{id}/audit 与 /bindings、任务列表与 per-bot
   assignee 聚合、delete-my-data dry_run 预览/确认），
   healthBar/saveTimezone 为单通道形状映射，非第二通道。
钉名测试等强重定向：fe25 守卫 383→363 键零调用 0、
fullaccept loopback 改钉 fetch URL、global26/cross-device/
botconsole g1/h1/islands/push/monaco 改钉 canonical 名；
新增 test_fe26_adapter_dedupe 守卫（已删名不得回潮 +
收敛端点字面恰一处）。
零调用 1→0，键 383→363。

| 计数 | 基线 6b75ecf2 | 本批 | 说明 |
|---|---|---|---|
| 作者源 | 988,680B | 986,272B | -2,408，删重复通道+死键 |
| innerHTML/data-act（作者源） | 0/0 | 0/0 | 未增 |
| addEventListener（作者源） | 5 | 5 | 同步线基线，未增 |
| !important（作者源） | 0 | 0 | 未增，零新 CSS |
| 双入口 md5 | 16ed0b59 | c13ae8d8 | ui2-clean 与 ui2-workbench 相等 |

验证：typecheck 干净、canonical build:islands 65 modules
bundle 640,821B 重注入、sync 双入口 md5 相等；pytest
fe26/fe25/fullaccept-loopback/global26/push 15 过、
pages35/monaco/botconsole 27 过、g1 端点 1 过。
已知基线陈旧：test_frontend_five_islands 11 败在基线即败
（listener 基线已 5、深色已接、xterm 依赖、文件清单），
非本批；cross-device 桌面 fixture 本机 venv 缺模块报错，
UI 钩子字符串实盘核在位。未动固定名/staging/releases/
latest，未正式发布，enterprise/ee 未碰。待串行合并。
