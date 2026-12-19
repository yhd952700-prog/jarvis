# 五家前端逐模块比较表（2026-12-19）

依据 Hughes《五家前端成熟源码引入、替换与清理指令》。审计：jarvis-2.0-programme/AUDIT-five-frontend-modules-20261219.md、AUDIT-jarvis-chat-roster-frontend-20261219.md。
权威树裁定（本线）：ui2-clean 为唯一工作台源（网关默认入口、Hughes 三区形态）；frontend/ 为 React 组件/构建层供 islands；console-src 为旧控制台回滚面，后续退役另批；不再新增第四套。
外观：三区、左栏一行、菜单工作/组织架构/连接模型/设置、用量只在设置、底部连接应用/工具/技能、吉祥物家族、无系统 Bot。

| 模块 | 处置 | 来源（commit/许可证） | 理由/后端契约 |
|---|---|---|---|
| 聊天流式渲染 | 完整替换（本批） | OpenMausBot markdown-stream-blocks/transcript-follow a6a2b8b4 Apache-2.0；Rakazo chat-ui 形态 1cf4ae33 Apache-2.0 | 流式块切分+跟随滚动替全量 innerHTML 强滚底；POST /v1/chat/stream SSE 不变 |
| 员工列表 | 完整替换（本批） | OpenMausBot bot-panel rows/Sidebar 逻辑 a6a2b8b4 Apache-2.0 | React island 替 rosterHTML 字符串拼接；GET /v1/workbench/bots、置顶/隐藏/未读偏好保留 |
| 员工创建 | 完整替换（本批） | Rakazo create-bot-dialog 1cf4ae33 / OpenMausBot NewBotDialog a6a2b8b4 Apache-2.0 | 三项表单 island；live 接 creation-drafts 草稿→确认→落库（此前页面零调用），取消/失败 discard |
| 多员工协作 | 引入（下批） | OpenMausBot room-feed + Paperclip coordinator 76e93e69 MIT | room=Space 协作面；交接/NeedsYou 补主管层 |
| 任务 | 提取逻辑（下批） | Paperclip issues/responsibilities/org-chart MIT | 五家唯一完整任务系统；等 Task 契约对齐 |
| 审批权限 | 四档 island（第二批片C） | Paperclip Approvals/access 76e93e69 MIT + OpenClaw standing-grant 形态 66c4daa2 MIT | 设置权限组四档 select 改 model-usage-island，敏感/保留恒问，服务端裁定不变；审批卡已在聊天 island |
| 电脑面板 | 引入（下批） | OpenMausBot BrowserPanel Apache-2.0 | 右区画面流+Agent 光标；禁假画面，等电脑契约同批 |
| 终端 | 提取逻辑（下批） | Hermes terminal f475d8c5 MIT + xterm 直接依赖 | 持久/恢复/pty 流；不搬 Electron IPC |
| 文件成果 | 引入（下批） | Paperclip artifacts MIT + OpenMausBot file-viewers Apache-2.0 | 成果卡/预览互补 |
| Skills/MCP | 引入（下批） | Hermes capabilities MIT + Rakazo plugins Apache-2.0 | 目录/详情+MCP 表单 |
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
- draftForm 编辑表单（1 定义+1 调用）：高级资料字段创建 island 尚未覆盖，
  创建路径已唯一走 island；下批员工资料 island 统一创建/编辑后整删
  draftForm/renderAvGrid。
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

## 第二批片C计数（连接向导 + 模型/用量/审批，基线 73d41f07）

口径同上（作者源剔除注入 bundle）。

| 指标 | 基线 | 本批 | 说明 |
|---|---|---|---|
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
