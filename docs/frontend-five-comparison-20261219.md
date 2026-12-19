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
| 审批权限 | 引入（下批） | Paperclip Approvals/access MIT + OpenClaw standing-grant 形态 66c4daa2 MIT | 服务端裁定不变，前端只呈现；演示审批卡与真卡合并 |
| 电脑面板 | 引入（下批） | OpenMausBot BrowserPanel Apache-2.0 | 右区画面流+Agent 光标；禁假画面，等电脑契约同批 |
| 终端 | 提取逻辑（下批） | Hermes terminal f475d8c5 MIT + xterm 直接依赖 | 持久/恢复/pty 流；不搬 Electron IPC |
| 文件成果 | 引入（下批） | Paperclip artifacts MIT + OpenMausBot file-viewers Apache-2.0 | 成果卡/预览互补 |
| Skills/MCP | 引入（下批） | Hermes capabilities MIT + Rakazo plugins Apache-2.0 | 目录/详情+MCP 表单 |
| 连接应用 | 提取逻辑（下批） | Paperclip features/connections MIT | 连接向导状态机带架构测试 |
| 模型 | 引入（下批） | Rakazo model-settings Apache-2.0 | 按角色选模+兼容端点贴 Model Hub |
| 用量 | 引入（下批） | Paperclip Costs/budgets MIT | 用量只在设置；软预算贴裁定 |
| 事件通知 | 提取逻辑（下批） | Paperclip LiveUpdatesProvider MIT + OpenMausBot inbox | 单 socket 失效批处理为地基 |
| 会话 | 提取逻辑（下批） | Hermes session hooks MIT + Rakazo thread 查找/置顶 | UI 保 JARVIS 形态 |
| 桌面三区壳 | 保留+学形态 | Rakazo shell/app-rail Apache-2.0 | 三区锁定不搬整壳 |
| 手机 Companion | 保留+学形态 | Rakazo mobile 信息架构 Apache-2.0 | RN 不移植，同组件响应式 |
| 设计系统 | 保留 | JARVIS 令牌唯一源 | 不引入 Tailwind 第二色板；上游类名映射令牌 |
| frontend/ 旧组件库 | 清理（分批） | 自研未接后端 | AgentList/AgentCard/useWebSocket 模型错位无消费者，islands 覆盖后删；ChatWindow/ChatMessage 不采用一并删 |
| console-src 旧控制台 | 合并/退役（另批） | 自研 | 回滚面，退役须正典登记+打包同步 |

许可证：Rakazo/OpenMausBot Apache-2.0（LICENSE+NOTICE 保留，enterprise/ 禁）；Paperclip/Hermes/OpenClaw MIT 版权行保留；OpenClaw THIRD_PARTY_NOTICES 随件。第三方剔除遥测/品牌资产；mermaid/katex/pdfjs 懒加载登记 SBOM。
