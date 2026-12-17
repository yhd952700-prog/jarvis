# 四家核心落地 — 后续批次计划

对照：DS Bot / OpenBot(CopilotKit) / OpenMausBot / Rakazo 调研
（`~/workspace/jarvis-ui-benchmark/`，2026-12-15）。批1（真机门批，
fix/v1-benchmark-batch1）已落地：零表单一句话建 Bot、starter tasks、
活动日志可见、用量可见、默认值零提问（建 Bot/时区）、吉祥物启动窗。
无账号墙与连模型一屏由 FIX6（fix/v1-no-account-wall）并行落地，不在本计划重复。

原则（四家共识）：无账号墙、默认值静默应用、聊天即设置、工程概念藏起来、
唯一关卡是连模型、吉祥物第一秒在场。每批：可验证项先行、已有不重做报证据、
真实测试回归、本地提交候选报主线复核，不合并/不发布/不覆盖安装包。

## 批2 — 引擎与模型接入（BYO 引擎 / 订阅登录）

- BYO 引擎（OpenBot「Bring your own agent」/ OpenMausBot Engines / DS Bot 本地 agent bot）：
  设置里「连接我已有的 Agent」：选框架或「我已在跑的 Agent」→ 地址+Key →
  保存前服务端试运行端点，通了才建 Bot。复用现有 ModelManager/连接中心，
  先核查已有 provider/CLI 探测面，缺什么补什么。
- 订阅登录（四家共同前门）：ChatGPT/Claude 计划「Sign in with my plan」
  排在 API key 之前，浏览器 OAuth 完成，App 内不收密码；API key 折叠为
  「其他连接方式」。与 FIX6 连模型一屏衔接（FIX6 先落一屏骨架，本批补订阅通道）。
- 验收：无 Key 新机 → 订阅登录 → 首聊成功；BYO 端点试运行失败给出人话原因。

## 批3 — 频道与多端（频道 / 多端）

- 频道（OpenMausBot 手机远程 / Rakazo 服务器）：把 Bot 接到外部频道
  （先核查现有连接器面：Telegram/微信桥已删不复活，候选 Telegram Bot API、
  邮件、Webhook）；频道里审批卡 Allow/Deny 与桌面一致。
- 多端：手机远程访问走托管 HTTPS 地址 + 邮箱验证码（OpenMausBot 式），
  或局域网直连；PWA 已有面先核查。远程默认关、显式开、随时关。
- 验收：手机打开同一 Bot 列表、发消息、批一张审批卡；关远程后外部不可达。

## 批4 — 团队（团队导入 / 聊天建团队 / 群 Goal）

- 团队导入（DS Bot 导入 DSH 团队）：检测已有 Bot 团队/导出包 → 一屏
  「把现成团队复制进来？」只读源、复制入；无现成团队的用户永不见此屏。
- 聊天建团队（DS Bot Chief / Rakazo Chief）：跟主 Bot 说一句话
  「给我组个写手+程序员团队」→ 它建 Bot+群聊并汇报；建 Bot 工具面
  已有（chat tools），补群聊创建与编排提示词、审批闸（批量建 Bot 要批）。
- 群 Goal：群聊里给一个目标，主 Bot 拆解分派、成员在群里汇报进度、
  完成汇总；复用 routines/agent_goal 与共享话题面。
- 验收：一句话建团队全程聊天内完成；群 Goal 有分派/进度/汇总三段可见记录。

## 批5 — 部署形态（选服务器 / setup link）

- 选服务器（Rakazo Choose a server）：桌面首启一屏三选一
  「这台电脑（默认）/ 已有实例 / 云端」；默认项预选、回车即过，
  不选不问第二遍。数据目录默认静默（FIX6 已落）+ 可选「换个位置…」。
- setup link（Rakazo 公开服务器防抢注）：远程/公开实例首设要求服务器侧
  生成 15 分钟一次性 setup link，建完永久关闭注册；本机回环不触发。
- 验收：公开实例无 setup link 建不了账号；link 过期/用过即失效。

## 批6 — Routines 与电脑接管

- routines（OpenBot Routines 面）：现有例行程序页对齐四家形态：
  自然语言建（「每天早上 8 点给我简报」一句话）、列表一眼看下次运行、
  运行记录进活动日志。先核查现有 routines 面缺口再补。
- 电脑接管（OpenMausBot Computer 面板 / Rakazo Take control）：
  Bot 云桌面/本地桌面实时预览 + 「接管」按钮在浏览器里操作；
  现有 Computers 页与 LiveComputer 组件为基，先核查白名单闸与预览帧率。
- 验收：接管全程有可见指示、随时可断；Bot 动作仍走审批闸。

## 批7 — AG-UI 与打磨

- AG-UI（OpenBot 协议面）：评估 AG-UI 事件协议接入（工具调用/状态
  同步/生成式 UI），先出兼容性报告再决定是否落地，不为协议而协议。
- 全面打磨轮：四家截图逐屏对照（首启/建 Bot/设置/用量/活动），
  点击数复测（安装→首聊步数），真机验收后才谈合并发布。

## 排期与依赖

批2（引擎/订阅）→ 批4（团队，依赖批1 零表单建 Bot）→ 批6（routines/接管）
→ 批3（频道/多端，依赖批2 模型面稳定）→ 批5（部署形态）→ 批7（AG-UI/打磨）。
每批开工前先核查 FIX6 合入状态与暂挂清单；涉及账号/注册面的批次
（批5 setup link）等 FIX6 无账号墙定版后再动，避免双线撞车。
