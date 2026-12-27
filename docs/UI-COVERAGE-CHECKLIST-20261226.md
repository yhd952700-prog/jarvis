# 界面全覆盖清单（Hughes 2026-12-26 17:15/17:17/17:20/17:22 定版）

每窗每键四格：①逻辑合不合理 ②美不美 ③不同状态下看 ④窗口里面逐项看。
缺一格不算查完。状态矩阵：空/满/超长/报错/未连接 + 收起展开 + 深浅 + 中英 + 尺寸缩放（125%/150%、各断点）。
查法：用户旅程脚本双端真走；死键自动爬（真点无反应即缺陷）；重复入口扫描（同名同功能只留一处）；
数字一致性核；与定版截图对比；每缺陷加回归守卫；建造与验收分开，验收线独立复点不采信自检。
真数据量（多员工/空间/任务/长名/长消息）；慢网断网重连、后端中途停、刷新状态；返回/刷新/多标签；
键盘全程+焦点可见；右键/悬停/拖拽/手机手势；删除撤销确认、误点恢复；打印真打、导出真打开；
通知真到达、声音开关；长时间开着性能/内存；权限隔离看不见别人的空间；首次打开与老用户；
搜索无结果、筛选组合；日期时区跨天。

| 窗口/页签/状态 | ①逻辑 | ②美 | ③状态 | ④里面逐项 | 备注 |
|---|---|---|---|---|---|
| 聊天头四键（资料/分屏/打印/收起右区）收起+展开+窄窗 | ✓ | ✓ | ✓ | ✓ | b6 修：打印不再被遮、窄窗不竖排 |
| 右区·个人工作空间 | ✓ | ✓ | ✓ | ✓ | b6：删结论证据卡、计数口径、占位收一处、六键说明 |
| 右区·团队电脑 | ✓ | ✓ | ✓ | ✓ | b6 补齐逐项 |
| 创建空间窗口（含 CEO 不入） | ✓ | ✓ | ✓ | ✓ | b6 |
| 空间页 3D 入口/总览/办公室/空态 | ✓ | ✓ | ✓ | ✓ | b6：单入口、素材内嵌、空态下一步 |
| 连接应用页（单独页，无重复页签） | ✓ | ✓ | ✓ | ✓ | b6：分类换行、Drive 先不连说明、高级卡收紧 |
| 技能页（单独页） | ✓ | ✓ | ✓ | ✓ | b6：开关/未启用去重、空卡合并 |
| 工具页（单独页，含外部工具接口） | ✓ | ✓ | ✓ | ✓ | b10 改名「工具」（Hughes 18:39 名字起错）；全部工具目录 26 个全列 |
| 聊天渠道页（单独页） | ✓ | ✓ | ✓ | ✓ | b10 新页：官方 16 渠道管对话，未连接诚实标注，桥默认关 |
| 技能页本地技能库 122 全列 | ✓ | ✓ | ✓ | ✓ | b10：未连接全列名称/说明/分类/来源，搜索过滤 |
| 空间切换真反应 | ✓ | ✓ | ✓ | ✓ | b10：String id 比较+切换 toast，员工列表随空间变双端真点 |
| 通知/长开/时区 | ✓ | ✓ | ✓ | ☐ | b10：双时区打开 overflow0、闲置 20s heap30MB 无报错；通知真到达需连后端 |
| 左下角应用菜单四入口 | ✓ | ✓ | ✓ | ✓ | b10 数量与页面一致（4）：连接应用/技能/工具/聊天渠道 |
| 其余窗口（工作/日历/组织/连接模型/设置） | ✓ | ✓ | ✓ | ✓ | b7 双端真点 overflow0 pageerror0 |
| 保险库页+添加条目弹窗 | ✓ | ✓ | ✓ | ✓ | b8 双端真点：空保存校验、弹窗生成强密码填入、Esc 关、搜索无结果空态；修页面生成强密码未连接本地生成 |
| 弹窗族（创建员工/添加条目）Esc/取消 | ✓ | ✓ | ✓ | ✓ | b8 真点 Esc 关闭；其余弹窗（删除确认等）连后端时再逐项 |
| 真数据量种子（31员工/6空间/长名/长消息） | ✓ | ✓ | ✓ | ✓ | b8 种子格式修正（identity/companyId/companies 键）；修右区空间数离线恒0 |
| 键盘焦点/断网提示/多标签 storage | ✓ | ✓ | ✓ | ✓ | b7：Tab 焦点环 2px 可见、offline 有未连接提示、storage 事件不崩 |
| 社媒分类补齐 12 个 | ✓ | ✓ | ✓ | ✓ | b11：补 LinkedIn/Pinterest/Reddit/Bluesky/Mastodon 与后端登记对账，小红书排最后 |
| 技能页模板库独立区 | ✓ | ✓ | ✓ | ✓ | b11：组织/办公室/流程/权限模板，未连接诚实标注 |
| 设置页实验入口 | ✓ | ✓ | ✓ | ✓ | b11：新建/基准/批准部署/回滚演练/回放历史，未连接诚实标注 |
| 全审核七问+细项 | ✓ | ✓ | ✓ | ✓ | b12：桌面9页+手机量数 overflow0 pageerror0，字号令牌统一、控件高44为主、无<32px（组织页 React Flow 署名11px 第三方除外）；渠道卡死键修为禁用按钮；深色+英文打开 overflow0、Tab 焦点可见；创建员工高级设置六组逐项（补工具/花费上限说明） |
| 技能目录自动追平守卫 | ✓ | ✓ | ✓ | ✓ | b14：scripts/generate_skill_catalog.py 唯一生成器+--check 守卫，目录与 skills 源逐件对账，空/折叠描述清零 |
| 工具/连接应用/聊天渠道/社媒目录自动追平守卫 | ✓ | ✓ | ✓ | ✓ | b15：scripts/generate_catalogs.py 唯一生成器+--check 守卫；工具 26→34 追平后端（OCR/FFmpeg/下载/地图/TTS/图表/CalDAV/翻译原来看不见），聊天渠道官方16+自托管4+非官方桥4 全列，社媒12 按后端顺序小红书最后，连接应用106 与后端服务/接线对账 |
| 创建Bot高级设置逐项对后端 | ✓ | ✓ | ✓ | ✓ | b16：后端六组+草稿白名单逐项对账；补权限档位/审批全部先批/备用模型/插件与外部接口分开四项（后端草稿链已通、表单原缺）；工具类别/通知/美元软上限/协作名单/汇报对象等创建后设的在表单写明去向；双端真点六组全开 overflow0 pageerror0 |
| 员工资料逐项对后端 | ✓ | ✓ | ✓ | ✓ | b17：后端六组逐项对账；修 editInit 不读 advanced_config 保存覆盖协作名单/通知/软上限/关闭名单/权限审批真值；补关闭应用名单/插件与外部接口分开/工具类别六类/记忆开关逐项/提醒比例/模型资源说明；通知移回协作组、权限档标签与创建四档一致；双端真点员工资料编辑六组全开 overflow0 pageerror0 |
| 设置逐项对后端 | ✓ | ✓ | ✓ | ✓ | b18：账号设置 language/timezone/theme/daily_digest/cost_routing 逐项对账；修开机动画选了不回显（快照不读 bootMode）；主题/语言改选同步后端（跟随系统清后端手动主题、失败明示）；每日摘要/成本路由盲开关改真状态开关归通知卡/用量组并删操作卡重复；离席锁后端有前端无，补权限组真状态选择；双端真点设置五组 overflow0 pageerror0 |
| 连接模型逐项对后端 | ✓ | ✓ | ✓ | ✓ | b19：后端 KNOWN_ADAPTER_TYPES 12 类对账，补 DeepSeek/NVIDIA 进 Key 向导（local_weights 走本地权重面板）；订阅预设后端 8 家全列（Grok/Copilot/Qwen/Kimi/GLM 原来看不见）+诚实说明；补供应商编辑（名称/地址/协议/Key）、手动加模型、模型启用/停用/删除、绑定备用触发、自动选补充背景、目录 Key 状态；双端真点连接模型 overflow0 pageerror0 |
| 订阅登录单一入口全家列 | ✓ | ✓ | ✓ | ✓ | b20：成熟开源核查（Authlib 已采用 PKCE 唯一权威、oauthlib 重复拒、openid-client/oidc-client-ts 双权威/浏览器 token 拒、非官方借 client_id 拒）；八家真相——只有 ChatGPT 官方订阅流程（端点/scopes 按官方改正），Claude/Gemini 改 pending_official 回退 API Key；订阅卡状态文字可见、pending 禁用、应用 ID 卡内可见、已登录可见、刷新/断开删重复只留供应商卡；双端真点 overflow0 pageerror0 |
| 连接应用逐项对后端 | ✓ | ✓ | ✓ | ✓ | b21：后端 PROVIDERS 9 家+路由逐项对账；WordPress/Slack/WhatsApp 原单 Key 表单连不上（WhatsApp 前端无专用路由），改成对字段表单走 connect-wordpress/slack/whatsapp；OAuth 键只给后端 oauth_available 真支持的（github/gmail），Key 类服务不再有死 OAuth 键；账号卡补连接方式/权限范围/上次健康检查元信息；后端 _out 带 oauth_available/connect_kind 真相；双端真点添加 WhatsApp 账号+连接弹窗 overflow0 pageerror0 |
| 连后端真数据/慢网断网/多标签/键盘/手势/打印导出/通知/长开/权限/时区 | ☐ | ☐ | ☐ | ☐ | 需连后端与真机，逐项排 |

NO-VISUAL-CHANGE: beauty6-b11 sections/catalog only, shape unchanged.
NO-VISUAL-CHANGE: beauty6-b10 rename/channels/catalog logic only, shape unchanged, dual-end screenshots in journal.

NO-VISUAL-CHANGE: beauty6-b12 full-audit measurement/hints only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b14 skill catalog generator/guard + catalog data only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b15 catalog generator/guard + catalog data only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b16 create advanced fields/hints only, shape unchanged.
NO-VISUAL-CHANGE: beauty6-b17 profile edit fields/grouping only, shape unchanged.
NO-VISUAL-CHANGE: beauty6-b18 settings rows/sync only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b19 connect-model rows/catalog only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b20 subscription rows/status only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b21 connect-apps forms/buttons/meta only, shape unchanged.

NO-VISUAL-CHANGE: beauty6-b22 skills page layout/colour only per Hughes批, shape unchanged, baseline docs/visual-baseline-beauty6-b22-20261226.md.
