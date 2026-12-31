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

## 二十二问细项清单（Hughes 2026-12-26 21:25–21:31 定版）

顺序：先补齐后端所有前端体现，再审逻辑/合理/好看/位置/对称。
每页每键过二十二问，逐项打勾，缺一格不算查完；汇报写清查了哪几问、哪几问还没查。
查法硬条：横着比——所有页面截图并排比对齐、字体、间距、颜色，单页好看不算。

| # | 问 | 细项 | 本批状态 |
|---|---|---|---|
| 1 | 看得懂吗 | 标题/按钮/标签/说明/错误全中文；英文小字对账；缩写展开；数字带单位；时间写清哪天几点 | b23 五族中文入口 ✓；全站逐页续查 |
| 2 | 找得到吗 | 分类标签/搜索/筛选组合/排序/最近用过/收藏；搜不到有说明；结果数写清 | b22 技能页 ✓；其余目录续查 |
| 3 | 状态分得清吗 | 开关/已连接未连接连接中/待批准已批准已拒绝/成功失败进行中，颜色+文字双标 | b22 状态色统一 ✓；b23 同步开关系真状态 ✓ |
| 4 | 点了有反应吗 | 每键真点；悬停变化；按下反馈；加载转圈；成功提示；失败说清为什么和下一步 | 双端真点每批 ✓ |
| 5 | 重复吗 | 入口/标签/说明/计数重复合并删一，只留一处权威 | b6/b10/b18/b20 删重复 ✓；续扫 |
| 6 | 空的时候好看吗 | 没员工/没空间/没任务/没消息/没连接/搜不到，空态有图有话有下一步 | 多批 ✓；续查 |
| 7 | 多了还撑得住吗 | 长名截断省略号；长文本换行不溢出；几百条滚动顺；图片失败占位 | b8 真数据量 ✓；续查 |
| 8 | 手机上一样吗 | 键够大；字够看；底部导航不遮挡；横竖屏；安全区 | 双端真点每批 ✓ |
| 9 | 后端有的都体现了吗 | 能力/设置/状态/目录/错误前端有地方看有地方改；没接通明标；守卫防藏 | b23 没体现5族补齐 ✓；全量字段对账续批 |
| 10 | 数字对得上吗 | 总数/计数/用量与后端真数一致，不写死假数 | 目录生成器对账 ✓；续查 |
| 11 | 删错了能救吗 | 删除先确认；能撤销；没保存离开提醒；不丢东西 | b9 删除确认 ✓；续查 |
| 12 | 断网/慢的时候呢 | 没连接/加载中/出错/重连人话说明，不白屏不假成功 | b7/b9 ✓；连后端续查 |
| 13 | 刷新回来还在吗 | 刷新/返回/多标签状态不丢不乱 | b7 ✓；续查 |
| 14 | 键盘能走完吗 | 键盘点完所有键；焦点可见；右键/悬停/拖拽该有有 | b7/b12 ✓；续查 |
| 15 | 深色/英文一样吗 | 深色模式/英文界面同查不溢出不缺字 | b12 ✓；新串 en 同轮 |
| 16 | 第一次来懂吗 | 新手知道先干什么；老用户不被引导烦 | 续查 |
| 17 | 等得起吗 | 长开不卡；通知真到达；打印真打；导出真打开 | b9 打印导出 ✓；通知待连后端 |
| 18 | 权限分得清吗 | 谁能看谁能改；空间不串；对外发送必经 Hughes 批准 | 待连后端真验 |
| 19 | 时间对吗 | 日期/时区/跨天提醒不错位 | b10 双时区 ✓；跨天待验 |
| 20 | 弹窗压得住吗 | 弹窗层级/滚动条/长文本截断不遮挡；Esc/点外关闭；焦点在弹窗 | b8 ✓；续查 |
| 21 | 图标认得出吗 | 图标大小统一、意思一眼懂 | 续查 |
| 22 | 跟定版比变了吗 | 每批截图对定版；形状/入口/位置没 Hughes 批准不许变 | 每批形状不动 ✓ |

细项补充（Hughes 21:30）：对齐字体三档字号全站统一、间距一档对齐、卡片圆角边框阴影统一；
颜色背景/卡片/主次危险按钮/状态色全站一套对比度够；不对称左右区宽/卡高/按钮大小/图标位置横比逐项量；
表单必填标清/填错当场提示/保存确认/默认值合理；列表排序筛选分页选中批量空列表；
聊天发送撤回引用附件图片长消息打字状态时间；右区任务结果证据电脑计数空态折叠记住；
创建 Bot 身份头像模型权限高级逐项创建完真能聊；连接类五目录每项状态开关说明中文全查。

| 后端没体现5族补齐（图片理解/多端同步/技术运维/信任状态/工作区名字） | ✓ | ✓ | ✓ | ✓ | b23：设置通用组「后端能力全体现」卡，适配器真路由，未连接诚实标注，双端真点 |
NO-VISUAL-CHANGE: beauty6-b23 settings card rows only, shape unchanged, baseline docs/visual-baseline-beauty6-b23-20261226.md.

## 定版：设计规范二十块 + 二十四查法 + 前后端接通十类（Hughes 2026-12-26 21:36–21:38 定版，b24）

完整版 = 二十二问 + 二十四查法 + 逐页内部 + 像素级细项 + 使用者旅程 + 后端所有体现前端。
顺序：先补齐后端所有前端体现，再逐页审逻辑/合理/好看/位置/对称。
每键标四档：已接通 / 只有入口（等 Hughes 安装后自己接通账号）/ 没体现（必须补）/ 死键（必须清零）。
假成功清零；没查的项汇报明说，不冒充查完；Hughes 圈新毛病当场加进清单并加回归守卫。

### 设计规范二十块（档位量：不在档位里的数就是不合格）
字（字号/字重/行高/字间距，标题正文小字数字代码五种）· 色（主辅背景卡片边框文字三档灰状态四色深色一套对比度下限）·
距（间距档 4/8/12/16/24/32、页面边距、卡片/按钮内距、图标文字距）· 形（圆角档、边框粗细、阴影档、卡高、按钮高、输入框高、列表行高）·
图标（尺寸档、线条粗细、风格统一、跟文字对齐）· 动（动画时长缓动、打开关闭悬停按下加载、吉祥物动作跟真状态、动画能关）·
声（通知/完成/出错声、音量、免打扰）· 触（手机最小点击区、手势、长按、滑动）·
文案（按钮动词开头、错误人话加下一步、空状态有引导、数字带单位、时间格式统一）·
无障碍（对比度、焦点框、键盘顺序、屏幕阅读标签、字体放大不溢出）·
布局（三区宽度、折叠宽度、最小窗口、手机断点、内容最大宽、栅格列数）·
层级（弹窗/菜单/通知/提示上下层全站一致）· 状态样式（悬停/按下/选中/禁用/加载/出错全站一套）·
表单样式（标签位置、必填星、错误红字位置、帮助文字、保存按钮位置）·
表格样式（表头、行高、斑马纹、排序箭头、列宽、空表格）·
图表样式（颜色顺序、坐标轴、图例、数字格式、空图表）·
图片样式（圆角、比例、加载/失败占位、头像大小档）· 滚动样式（滚动条粗细颜色、出现时机、回到顶部）·
吉祥物规范（大小档、位置、状态动作、深浅背景、家族头像用法）·
品牌规范（名字写法、标志用法、主色、字体，不许随手改）。

### 二十四查法
真点法（每键真点记反应）· 横比法（全页截图并排量对齐字体间距颜色）· 状态矩阵法（每页十种状态逐格）·
使用者旅程法（第一次打开走完整天，卡住记缺陷）· 死键爬虫法（自动爬键逐个点）· 重复扫描法（同名入口同义标签重复说明合并）·
计数对账法（页上数字跟后端真数自动对）· 真数据法（真数据量长名几百条再看）· 断网法（断网慢网后端关重连）·
刷新法（刷新返回多标签关了重开状态不丢）· 键盘法（只用键盘走完焦点可见）· 缩放法（窗口拉伸缩放 200% 字体放大不溢出）·
右键悬停拖拽法（右键菜单悬停提示拖拽排序逐个试）· 删除恢复法（删错确认撤销未保存提醒备份恢复真演练）·
打印导出法（打印真打出来看导出真打开看）· 通知法（通知真发到手机桌面）· 长开法（开几小时卡不卡内存涨不涨）·
权限法（换员工换空间串不串对外发送必问）· 新手老手法（第一次懂不懂老用户烦不烦各走一遍）·
搜索法（搜得到搜不到筛选组合空结果说明）· 时间法（跨天时区提醒准时）· 回归法（每缺陷加自动检查同毛病自动红）·
分离法（做的人和查的人分开不护短）· 截图定版法（每批截图对定版形状入口位置没批准不许变）。

### 前后端接通十类（每键逐类标档）
请求类（点了发请求参数对超时失败重试连点不重复发）· 回显类（后端数据全显示数字状态时间对长文本不截断关键）·
保存类（真保存成功提示失败说清刷新还在多设备同步）· 错误类（后端报错人话错误码翻译下一步不甩英文堆栈）·
权限类（没权限键隐藏或禁用说清权限改了立刻生效空间隔离）· 实时类（进度消息通知实时断线重连）·
文件类（上传真传下载真下预览真开导出真打开打印真打）· 账号类（连接状态真授权过期提示断开真断换账号干净）·
钱类（用量真数预算扣减对超支停账单对得上）· 任务类（派活真派进度真结果真回来证据真退回重做真）。

### 逐页审第一批（b24：工作页 / 组织页 / 日历页，逻辑·美观·位置·对称）
- 工作页：任务页签空态（暂无任务）+状态筛选+排序+审批中心未连接诚实标注；量到空卡居中窄（560）与审批卡全宽不对称，修空卡全宽对齐；双端真点 overflow0 pageerror0。
- 组织页：Hughes 顶卡+汇报链 guide 居中列，量到两块管理面板左对齐与居中列不对称，修面板居中同列；3D 办公室总览单入口；双端真点 overflow0 pageerror0。
- 日历页：工作页内日历页签，量到日期标题 28px（FullCalendar 默认盖过字号令牌）大于页标题 24px 不对称，修令牌 fs-20 且提高选择器权重；未连接诚实标注不显示假日程；双端真点 overflow0 pageerror0。
- 未查/待连后端：真任务派活进度结果、组织图有员工态拖拽、真日程新建导入、通知真到达、权限隔离真验——连后端/真机批次续查，不冒充。
NO-VISUAL-CHANGE: beauty6-b24 checklist finalization + three symmetry CSS fixes only, shape unchanged.

### Hughes圈缺陷第一位（b25：工作导航串 / 日历空框）
- 工作导航：桌面菜单「工作」原 view="work" 被 show 映射回聊天（空名册=创建Bot脸），手机已是 work-tasks；桌面 NAV 改 work-tasks，工作只进工作页、创建只从创建入口，守卫回归；双端真点菜单→工作页 overflow0 pageerror0。
- 日历空框：无事件不再渲染 FullCalendar 大空列表，改空状态（图话+新建日程下一步）；重复「还没连接后端」删一剩一；fc 键统一 ctl 高、今天禁用键提对比；页标题随日历页签变「日历」（菜单独立入口感，形状不动）；双端真点 overflow0 pageerror0。
- 未查/待连后端：真日程新建保存、真事件月/列表键、通知真到达、CI 终态。

### 逐页审第二批（b26：连接模型页 / 设置页 / 权限页，设计规范横比）
- 横比量测：三页 h2 24px、内容卡列宽 760px、输入高 44px 对齐；连接模型主按钮对（获取可用模型/连接）48px/fs-15 为主 CTA 档位、行内等高保留。
- 量到不对称一：高级面板执行键 .jc-adv-run 实测 48px（.page .btn-p ctl-modal 后置同权重盖过声明的 ctl 高），与三页其余键 44px 不齐；修后置同权重规则压回 ctl。
- 量到不对称二：设置搜索/文本输入实测 fs-15（.page input[type=text] 权重高于 .set-wrap input fs-14），与设置其余输入 fs-14 不齐；修设置域输入统一 fs-14。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：真 Key 连接保存、订阅真授权、设置真保存刷新、权限档位真改与隔离、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b26 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b26-20261226.md.

### 逐页审第三批（b27：技能页 / 工具页 / 连接应用页，设计规范横比）
- 横比量测：三页 h2 24px、节标题 17px 左缘 x304 对齐；技能/工具卡网格同为 316x156；三页主 CTA（新建技能/添加外部工具接口/添加自定义连接器）同为 48px/fs-15 主档保留；分类 chip fs-13 两页一致。
- 量到不对称一：技能/工具高级面板执行键 .jc-adv-run 实测 48px（ID 域 #view-skills .btn-p ctl-modal 主 CTA 规则连带盖住执行键），设置页执行键 44px；修 ID 域执行键压回 ctl（技能/工具/连接应用/保险库双端）。
- 量到不对称二：技能/连接应用搜索输入实测 fs-15（.page input[type=search]），三页其余输入 fs-14；修搜索输入统一 fs-14。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：技能开关真启停、工具真执行、连接应用真授权连接、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b27 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b27-20261226.md.

### 逐页审第四批（b28：聊天渠道页 / 保险库页 / 审批，设计规范横比）
- 横比量测：三页 h2 24px 左缘 x304、节标题 17px 对齐；渠道卡桌面 316x78 与技能/工具卡同宽；保险库主 CTA（添加条目）48px/fs-15 主档保留、其余键 44px、输入 fs-14；审批中心管理展开态控件全 44px/fs-14。
- 量到不对称一：聊天渠道状态 chip 实测 fs-12（fs-13 chip 规则列了连接应用/技能/工具/保险库漏了渠道），其余页 chip fs-13；修渠道 chip 双端统一 fs-13。
- 量到不对称二：手机聊天渠道卡仍三列挤压约 110px、未连接标签折行（700px 单列卡规则列了技能/工具/保险库漏了渠道），手机技能/工具/连接应用卡全宽单列；修渠道卡手机单列。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：渠道真账号授权收发、保险库真条目解锁查看、审批真批准拒绝、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b28 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b28-20261226.md.

### 逐页审第五批（b29：模板 / 知识页 / 文件页，设计规范横比）
- 横比量测：工作二级页桌面 h2 24px 左缘 x304、手机 20px；页签 chip fs-13/44px 三处一致；知识页键全 44px/fs-13、输入 44px/fs-14；文件页空态主 CTA（刷新）48px/fs-15 主档保留；模板（工作流与例行面板内流程模板）高级执行键 44px/fs-14。
- 量到不对称一：手机空态标题实测 20px（页标题档），桌面空态标题 fs-15（fs-15 空态标题规则列了 #view-work/#view-space 漏了 #phone）；修手机空态标题统一 fs-15。
- 量到不对称二：更多工具（高级）折叠 summary 实测 44px/fs-13，同页管理折叠（details.jc-adv）与设置 adv-fold 均为 ctl-lg 52px/fs-14（details.adv 无 ctl-lg 规则）；修更多工具折叠统一 ctl-lg/fs-14 双端。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：模板真执行、知识真入库检索、文件真上传下载预览、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b29 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b29-20261226.md.

### Hughes截图缺陷第一位（b30：欢迎页 / 第一个Bot聊天框 / 右侧工作空间）
- 欢迎页：吉祥物 84→96px 出场，内容垂直居中（实测中心对齐），三步胶囊 124/118/250 不等宽→三列等宽 grid、等高 ctl-lg，手机单列；创建键与三步同宽轴对齐。
- 第一个Bot聊天框：卡片上偏（margin sp-8）→16vh 居中距，顶部工具键 sp-10→ctl 44 统一，建议胶囊内容宽不等→三列等宽等高 ctl-lg，手机单列；两入口卡本已等宽 grid 保留。
- 右侧工作空间：卡片间距统一 sp-3，六键（暂停/停止/接管/成果/日志/刷新）grid 三列等宽加 min-width:0 防 nowrap 挤压不等。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：真创建第一个Bot后聊天真收发、建议真发、右侧真画面与六键真生效、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b30 Hughes screenshot symmetry fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b30-20261226.md.

### 逐页审第六批（b31：通知 / 审计 / 员工资料，设计规范横比）
- 横比量测：设置 h2 24px 左缘 x304、员工卡列宽 760px、键全 44px/fs-14；审计日志空态标题 fs-15/正文 fs-13 与空态档一致，收起/刷新键 44px；通知标题 fs-15、关闭键 44px，面板左缘 x16 与菜单/应用弹层同轴。
- 量到不对称一：桌面通知面板宽 224px、手机 320px，桌面长句折行断词、空态小字折两行；修桌面与手机同宽 320px。通知条目动作键 ctl-sm 36px（后置规则盖过 ctl）、kind 标签 fs-12，与关闭/审批键 44px、chip fs-13 不齐；修条目键 ctl、kind fs-13。
- 量到不对称二：员工资料高级折叠 summary ctl 44px，其余 adv 折叠 ctl-lg 52px/fs-14（b29）；资料头像 92px 与吉祥物档 96px 不齐；修折叠 ctl-lg/fs-14、头像 96px。无员工时资料弹窗不渲染，CSS 档位对齐、渲染态待连后端有员工后真点。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：通知真到达与条目动作真生效、审计真记录筛选导出、员工资料有员工态真改保存、CI 终态。
NO-VISUAL-CHANGE: beauty6-b31 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b31-20261226.md.

### 逐页审第七批（b32：消息气泡 / 输入框 / 弹窗，设计规范横比）
- 横比量测：弹窗真点创建第一位员工，桌面 560px/手机 358px、h3 fs-20、label fs-12、input 44px/fs-14、取消/确认等宽 260x48 fs-15、关闭键 44px，对齐不改；气泡 fs-15、输入框 comp-in 62px/input 44px fs-15/加号与发送键 44px/派任务 chip 44px fs-13，对齐。无员工态气泡与输入框不渲染，用真实 class fixture 量 CSS 档位，如实标注。
- 量到不对称一：桌面消息反应键高 19px、快捷键 37px、排队动作键 27px/fs-12，手机全 44px（全局规则），桌面低于 ctl 档；修三处统一 min-height ctl、排队键 fs-13。
- 量到不对称二：技能 chip 与 @提及键继承 fs-16，与 chip fs-13/菜单 fs-14 档不齐；修技能 chip fs-13、提及键 fs-14。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：有员工态气泡真渲染与反应真生效、输入框真发送与派任务、弹窗真创建保存、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b32 two symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b32-20261226.md.

### 逐页审第八批（b33：手机导航 / 深色 / 英文，设计规范横比）
- 横比量测：手机底栏菜单/通知/应用真点三键 44x52 ctl-lg 对齐；深色 body 背景/文字正确翻转（rgb23,20,16 / rgb240,233,218），桌面深色+英文 overflow0 pageerror0；英文底栏 Menu/Apps 标签对齐。
- 量到不对称一：手机顶栏全部空间/搜索/创建键高 40px，低于全站 ctl 44 档；修三键 min-height ctl。
- 量到不对称二：英文手机欢迎文案 ::before 仍中文（桌面欢迎已译 Welcome to Jarvis）；英文 Notifications 底栏标签宽于 44px 键溢出。修英文欢迎文案、通知键 min-width 76px。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：手机真导航全页（有员工态）、深色全页逐页、通知真到达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b33 mobile nav dark english symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b33-20261226.md.

### 逐页审第九批（b34：开机动画 / 吉祥物空间 / 3D，设计规范横比）
- 横比量测：双端真点跳过开机（跳过键 44px/fs-14 对齐、14 吉祥物全出场、问候/状态/副题在位）、菜单→组织架构、3D 办公室总览打开/关闭；舞台演员桌面 98px/手机 82px、吉祥物身 64/54px 档对齐，overflow0 pageerror0。无员工态舞台用真实 class fixture 量档，如实标注。
- 量到不对称一：手机开机场景/角色字 fs-10、工作字 fs-9（桌面 11.7），低于全站 fs-12 地板；状态字 fs-12 与 chip fs-13 不齐。修三处 fs-12 地板、状态 fs-13。
- 量到不对称二：吉祥物舞台标题 fs-13 与卡片 h3 fs-15 不齐，部门/气泡/状态 fs-12 与 chip fs-13 不齐；修标题 fs-15（说明 fs-13）、三处 fs-13。
- 量到不对称三：3D 顶栏标题 fs-13、状态 chip 高 32px/fs-12、关闭/创建键 fs-13 与 ctl fs-14 不齐，3D 入口键与空态正文继承 fs-16；修标题 fs-15、chip ctl/fs-13、键与正文 fs-14。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：有员工态舞台真渲染与点员工进聊天、3D 有空间真渲染/员工面板/楼层昼夜、开机真加载状态与 Hughes 视觉验收、CI 终态。
NO-VISUAL-CHANGE: beauty6-b34 boot mascot-space 3d symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b34-20261226.md.

### 逐页审第十批（b35：安装升级备份恢复 / 关于帮助，设计规范横比）
- 横比量测：双端真点菜单→设置，展开安装与离线/系统/能力与记忆/日常操作/系统类折叠，点关于与隐私查看、权限页签备份升级折叠；设置 h2 fs-24、行宽桌面 720/手机 316、键全 44px、set-line 标题 fs-15/说明 fs-13、set-row 标题 fs-15/副题 fs-12 对齐，overflow0 pageerror0。无后端诚实 501/未连接标注在位。
- 量到不对称一：手机 chip 动作键（安装、备份与恢复、反馈与支持）fs-13（#phone .chip 盖过 set-ctl chip fs-14），与 set-btn 键 fs-14 不齐；修手机 set-ctl chip fs-14。
- 量到不对称二：set-line 容器继承 fs-16 与 set-row fs-15 不齐；修 set-line fs-15。
- 量到不对称三：带副题折叠头高 57px、无副题 52px ctl-lg 不齐；修 fold-tx 行高 lh-tight，折叠头统一 ctl-lg。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：真安装入口、真检查更新/升级回滚、真备份恢复演练、关于真版本许可证、反馈工单真提交、CI 终态。
NO-VISUAL-CHANGE: beauty6-b35 install upgrade backup about symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b35-20261226.md.

### 逐页审第十一批（b36：左侧全部空间/搜索/收起 / 创建 Bot 高级，设计规范横比）
- 横比量测：双端真点全部空间菜单（条目 44px）、全局搜索（输入 44px/fs-15）、桌面收起/展开员工列表、创建第一位员工展开全部高级（输入/下拉 44px/fs-14、关闭键 44px、分组折叠头 44px/fs-14）对齐，overflow0 pageerror0。无后端空间加载 501 诚实 toast 在位；手机无收起键（抽屉形态）。
- 量到不对称一：桌面左侧四键（全部空间/搜索/收起/创建）40x40，手机顶栏同组键 44x44 ctl 档（b33 只修了手机）；空间菜单条目字继承 fs-16 与菜单 fs-14 不齐。修桌面四键 ctl 高/图标键 ctl 宽、菜单条目 fs-14。
- 量到不对称二：创建头像选项名 fs-11，低于全站 fs-12 地板（b34 同类）；修 fs-12 并同步两行高 calc。
- 量到不对称三：创建高级设置折叠头桌面 48px（手机长文案折行 76px），与 adv ctl-lg 52px 档（b29）不齐；修 min-height ctl-lg + 行高 lh-tight。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：有空间/有员工态左侧列表与切换刷新、搜索真结果、收起状态刷新记忆、创建真保存与高级项真生效、CI 终态。
NO-VISUAL-CHANGE: beauty6-b36 left space search collapse create-advanced symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b36-20261226.md.

### 逐页审第十二批（b37：技能页说明 / 工具 / 连接应用 / 聊天渠道复审，设计规范横比）
- Hughes 问全部技能怎么使用、是不是要本人逐个点：技能页顶原说明「技能管本事：员工会什么在这里开关」没讲清用法。修页顶人话：技能是员工的工作手册，已经装好，派活时自动调用不用逐个点；常用能力是开关、全部技能是目录。全部技能目录说明同步写明不用逐个启用。英文词典同轮补。
- 横比量测：双端真点应用菜单→技能/工具/连接应用/聊天渠道四页，h2 桌面 fs-24/手机 fs-20、说明 fs-15、节标题 fs-17、搜索 44px/fs-14、chip 44px/fs-13 对齐，overflow0 pageerror0。技能 592/工具 34/连接应用 106/聊天渠道 24 计数在页。
- 量到不对称一：技能/工具/聊天渠道卡正文继承 fs-16，与连接应用行名 fs-14/说明 fs-12 不齐；修 app-card fs-14。
- 量到不对称二：全部技能卡分类 chip 高 28px，与工具/渠道标签 chip 44px ctl 档不齐；修 min-height ctl。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：技能真开关绑定员工、派活真自动调用技能、工具真执行、应用真连接、渠道真收发、CI 终态。
NO-VISUAL-CHANGE: beauty6-b37 skills explanation tools apps channels symmetry, shape unchanged, baseline docs/visual-baseline-beauty6-b37-20261226.md.

### 逐页审第十三批（b38：工作 / 组织 / 日历复审，设计规范横比）
- 横比量测：双端真点菜单→工作/组织架构/日历，h2 桌面 fs-24/手机 fs-20、页签 chip 44px/fs-13、键全 44px 对齐，overflow0 pageerror0。无后端 501 诚实标注在位。
- 量到不对称一：桌面左侧搜索键 x134 宽44 与收起键 x159 宽44 重叠 19px（b36 四键升 ctl 后行总宽超左栏，搜索 span 被压到固定按钮之下）；修搜索 span flex:none、空间选择 flex:1 min-width:0 width:auto 让位收缩。
- 量到不对称二：组织页 3D 办公室总览 pill 贴页左 x304（手机 x17），与居中组织列 x597 宽518 不齐（b24 残留）；修 pill block + margin auto 居中对列。
- 量到不对称三：工作/日历 empty-state 容器继承 fs-16，与卡正文 fs-14 档（b37）及其标题 fs-15 不齐；修 empty-state fs-14。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：真任务派活与详情、组织有员工图与拖拽、真日程新建保存与月列表、通知真达、CI 终态。
NO-VISUAL-CHANGE: beauty6-b38 work org calendar symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b38-20261226.md.

### 逐页审第十四批（b39：连接模型 / 设置 / 权限 / 保险库 / 用量复审，设计规范横比）
- 横比量测：双端真点菜单→连接模型/设置，设置页签权限/保险库/用量；h2 fs-24、set-line fs-15、输入/下拉/键全 44px fs-14 对齐，overflow0 pageerror0。无后端 501 诚实标注在位。
- 量到不对称一：实验卡状态 chip fs-12（后置 .chip 规则盖过 fs-13 档，b28 渠道 chip 同类漏网），且长文案卡 chip 折到第二行（行高 78 vs 110、chip 位置不一）；修 app-card chip fs-13 + margin-left auto 右齐。
- 量到不对称二：连接模型高级行供应商归属空间下拉 max-width 230px，与同行显示名称 354px 不等宽（其余行全 354/354）；修 max-width none flex 等宽。
- 量到不对称三：手机设置导航搜索 207px + 页签行横滚，权限页签被截一半、保险库/用量在屏外，桌面五页签全见；修手机 nav 换行、搜索整行、五页签全见。
- 双端真点 overflow0 pageerror0；形状不动。未查/待连后端：真 Key 连接保存、订阅真授权、设置真保存刷新、权限档位真改隔离、保险库真条目解锁、用量真数据与预算生效、CI 终态。
NO-VISUAL-CHANGE: beauty6-b39 models settings permission vault usage symmetry CSS fixes only, shape unchanged, baseline docs/visual-baseline-beauty6-b39-20261226.md.

### Hughes 眼睛八类缺陷全站扫（2026-12-27，b39 顺带修，根因入回归）
- 根因（Hughes 问为什么没想到）：此前查的是规格、计数、点击有没有反应，没按使用者眼睛查逻辑——开关显示关却说文案自动开、名字叫全部却只给推荐、日历页没有月历、状态长得像按钮，这些规格量测全过、眼睛一眼就错。以后每页先问八句再量规格。
- 八类：①默认状态与文案矛盾（说自动开开关却关）②名字与内容不符（全部只给推荐、日历无月历）③状态做成按钮形 ④同排胶囊不等宽字不对齐 ⑤重复入口（工作日历/菜单日历）⑥未连接无连接按钮死路 ⑦文案串页 ⑧按钮切出屏幕。
- 本批修：①常用能力/工具 8+总闸默认绿开、点关再点开、本机保存刷新不丢（后端未连时先存这台设备，文案写明）；②连接应用选全部真显示全部 106（为你推荐独立小节在上、分类全列在下），日历页恒显真月历格（本月日期、今天高亮、有日程标记、点日期看当天日程、新建日程与日程列表在下）；③状态改色点+小字（技能/工具/渠道/实验/模板/技能库），不再按钮形；④查看详情/连接统一等宽 104px 等高字居中，分类改小字；⑤日历只留菜单一级入口，工作页去掉日历页签只管任务，重复清零；⑥聊天渠道 24 卡每卡连接按钮点开连接说明（官方填令牌、非官方默认关写风险、已连接显示状态+断开待真账号状态源），连接应用按钮统一连接、Drive 已跳过（可恢复）写清；⑦工具页文案改内置工具，不再串常用能力；⑧技能页右上技能库分类与用量完整入屏（搜索可收缩）。
- 守卫：tests/test_beauty6_b39_guards.py 覆盖八类标记防回归。逐页逐按钮清单见 docs/OWNER-EYE-AUDIT-20261227.md，未查明说未查，不写全好。

### 逐页审第十五批（b40：欢迎/聊天/右侧/组织/通知/模板/知识/文件/审计/员工资料/创建高级续审 + Hughes 紧急项）
- Hughes 紧急缺陷复现与修：①进过日历后点菜单工作仍停日历（工作子页状态残留 st.tab=calendar，show work-tasks 不重置）；修菜单工作强制 openTab tasks（防递归守卫），日历只从菜单日历进，日历页顶工作页签行去掉（日历是自己一页，不挂工作页签）。②系统推送未连接后端胶囊看不懂；修状态色点小字、文案人话「后端还没连上，推送暂时开不了，连上后点右边开启」，禁用按钮 title/aria 写清原因。③状态胶囊不对称丑没居中；修全站统一状态徽章一组件一档位：小色点+柔和底色+同高 ctl-sm+同字号 fs-13+字居中+左右内距一致，绿已连/黄待连/灰未连/红失败，不像按钮；chip 文字居中。④后端能力全体现长卡不能收缩；修整卡 details 默认收起只显标题+状态摘要、8 项每项可折叠。⑤连接应用不能收起全部展开；修分类小节可收缩、默认只展为你推荐其余收起（搜索/选分类时全展），全部 106 行仍在可滚动分节折叠。⑥所有者卡 H 头像素、边框生硬、留白不对称；修渐变头像+柔边框+对称内距+圆角阴影同档+姓名职责层级。⑦501 原文「后端返回 HTTP 501（http_501）」改人话「后端还没连上，这项暂时用不了，连上后重试」，错误码不再上屏。
- 深色/英文整页截图与像素细项量测见 docs/OWNER-EYE-AUDIT-20261227.md b40 节与 beauty6-b40 证据目录；未量/未验项明说，不写毫无瑕疵。
NO-VISUAL-CHANGE: beauty6-b40 owner-eye work/calendar routing status badge collapse owner card, shape unchanged, baseline docs/visual-baseline-beauty6-b40-20261226.md.

## 第十六批 beauty6-b41 每种体验细节（2026-12-27）
- [x] 聊天/派活/员工/空间/审批/文件/通知/设置/连接/手机/开机/出错/花钱逐种真点审计（双端 overflow0 pageerror0 raw501/undefined/NaN 无）
- [x] 出错同根去重：横幅在时「还没连上」toast 不再重复弹；通知面板四状态行全未连时收成一句人话
- [x] 面包屑只显上一级 › 当前（不再整条历史链）
- [x] 开机欢迎三步等高不折行（第 3 步短文案+title 说明）
- [x] 花钱：成本路由改「花费去向」人话；所有者卡满宽
- [ ] 真后端/真账号/真推送/真审批/真花费、Hughes 视觉验收

## 第十七批 beauty6-b42/b43/b45 3D总览+聊天布局+全旅程（2026-12-27）
- [x] 全旅程真走：开机→欢迎→连接模型→创建CEO→创建空间→负责人→成员→聊天三角色→派活→工作/文件→通知→设置→连接应用/技能/工具/渠道→3D总览→进3D办公室→手机，每步截图（beauty6-b42-20261226/ before/after）
- [x] 缺陷修：后端未连时创建员工/空间本机落存（原直接失败）；首跳页面返回按钮（原无退路）；面包屑占聊天网格列致聊天挤右窄条（根因 grid-column 跨行修）；3D总览暖底白卡缩略图、状态人话且不假报已连接；3D办公室真渲染（家具201件实测）
- [x] 3D工作室单独代码文件交付 your_files（living3d-chunk.ts + 说明）
- [ ] 真后端/真模型/真派活执行、Hughes视觉验收

## 第十八批 beauty6-b46 开机动画定版挑刺（2026-12-27，Hughes「就它了，按照这版来挑刺」）
- [x] 第五版定版不再选版；首帧黑闪修（宿主底 #0b1020→暖 #f7ead2）；时长 4.5s→约2.9s（简化0.8s）；点任意处/Esc/跳过键真跳过无残留（菜单可点验证）；焦点落跳过键；冷播热不播/设置关真生效；14图 data URI 14/14 加载；离线文案说实话「后端还没连上，先进工作台看看」禁假进度（状态只来自 /v1/health 真响应）；副标题澄清吉祥物家族≠已创建员工；深色版（multiply 压黑已修）+英文问候/状态/跳过；手机问候不压场景标、JARVIS 字在屏内、溢出0；音效无（默认静音）；低配粒子600/常1600、Reduced Motion 直达简化。
- [ ] 未验如实：Windows 真机/GPU 帧率、多屏 DPI、托盘重开、更新后首启/崩溃恢复重播策略、季节生日彩蛋（Hughes 口味决定未擅自加）、已创建员工数动态反映（现为家族定版编排不动）。

## 第十九批 beauty6-b47 3D办公室/多空间/多Bot规模（2026-12-27）
- [x] 总览：暖底白卡（b42）、缩略图吉祥物、人数/大小、状态摘要（等你处理/工作中/全员待命）、颜色标、长名截断、搜索（>6间出现）、右键置顶、上次打开标识、只渲染当前间其余摘要、空间无硬上限（十为示例）。
- [ ] 未验如实：真状态动作/工位对应/穿模路径/会议聚拢/通知气泡/审批举手（需真后端事件）、1000 Bot 只数据层、帧率真GPU/Windows、跨空间协作会议、批量归档/模板复制/权限模板（后端面）。
- 吉祥物家族审计（b47）：14成员画风统一（软蛋形+暖配色，截图02/07/08对照）、小尺寸靠配饰区分（围巾/耳机/蝴蝶结/帽）、CEO居中突出、深色底已修 multiply 压黑、注册表唯一源（mascot-family.ts+host global，开机/头像选择器动态读，3D 待接同一注册表如实标）、新增成员审核标准已写入注册表文件。13状态真驱动未验（需真后端）。

## 第二十批 beauty6-b48 接管收口（2026-12-27，前线异常结束后续）
- [x] 盘面核清勿重做：b40 工作/日历路由+状态胶囊+长卡折叠+机主卡+返回上一级+三角色+501人话；b41 13体验；b42/b43/b45 全旅程+3D总览暖底+聊天布局+独立3D代码文件（your_files living3d-chunk.ts+说明）；b46 开机第五版定版29条+6口味（家族注册表动态不写死14、隐私不露+可选离席锁、问候不带名/季节生日彩蛋/约3秒冷启动热不播/跳过提示/CEO轮换句/声音默认关，截图 beauty6-b46/ 含家族15/20模拟）；b47 3D总览搜索/置顶/状态/颜色/上次打开/只渲染当前间/空间无硬上限+吉祥物家族14审计。
- [x] 计数核对：技能602/工具42/聊天24/社交12 生成器 --check 同步；连接应用114（ci19 配套）；固定名按 integration 重建。
- [x] b48 守卫：开机6口味、家族注册表动态+新增审核标准、规模无上限（只渲染当前间+全局搜索）防回归。
- [ ] 未验如实：10空间/100Bot模拟截图（本地浏览器缓存已删、下载失败，待 CI artifact/浏览器恢复，脚本 beauty6-b48/scale.py 就绪）；真后端/真模型/真账号/真推送/真审批；Windows真机/GPU帧率/多屏DPI/托盘；3D真状态动作/穿模/会议聚拢（需真后端事件）；1000+Bot只数据层；Hughes视觉验收。

## 第二十一批 beauty6-b49 多窗口同步（2026-12-27）
- [x] 真缺陷修（30类#26 多窗口）：唯一 storage 监听原只管性能键，员工 KEY/空间 SKEY 一窗口写入另一窗口不重读，旧窗口下次保存静默覆盖新数据。修 jcStorageSync：两键重读校验形状（坏形状忽略保现状）、live 不读本地、清失效 sel/curCo、renderAll+renderSpaceList 后取消 saveSoon 防回写乒乓；守卫 test_beauty6_b49_storage 先红4后绿，b46-b49 共19 passed --noconftest（高载标注，终态 CI）。
- [x] sync 双入口 md5 一致 + build:sw sw revision 一致；形状不动。
- [ ] 未验如实：双窗口真浏览器截图对照（本地 Chromium 策略拦，脚本 beauty6-b49/audit.py 待 CI artifact/浏览器恢复，不假装）；主题/语言等偏好键多窗口即时同步（不丢数据，残留）；真后端/真账号；Windows/GPU；Hughes 视觉验收。

## 第二十二批 beauty6-b50 多窗口偏好同步（2026-12-27）
- [x] 真缺陷修（30类#26 残留+深色/英文/设置）：主题/语言/日期格式/时区/开机模式一窗口改另一窗口不即时同步（b49 明示残留），双窗口主题语言不一致、旧设置页可回存旧值。修 jcPrefStorageSync（host-settings 唯一源）：五键 storage 监听、值校验垃圾忽略、只应用不回写 localStorage/后端不 toast 防乒乓、重渲设置页；守卫 test_beauty6_b50_pref_sync 先红4后绿，b46-b50 共23 passed --noconftest（高载标注，终态 CI），node --check 过。
- [x] sync 双入口一致；形状不动（纯同步逻辑）。
- [ ] 未验如实：双窗口真浏览器截图对照（本地 Chromium 策略拦，待 CI artifact/浏览器恢复，不假装）；真后端主题/语言同步；Windows/GPU；Hughes 视觉验收。

## 第二十三批 beauty6-b51 长开隐藏轮询（2026-12-27）
- [x] 真缺陷修（30类 长开性能）：页面隐藏（最小化/切走/过夜）时三处宿主定时器仍空转——600ms 3D入口按钮定位扫描、1500ms 3D办公室快照渲染轮询、30s 主机健康网络轮询；同类提醒/配对轮询早有 document.hidden 守卫，此三处漏。修三处跳 tick（不杀定时器，回页下一 tick 自恢复）；守卫 test_beauty6_b51_hidden_poll 先红3后绿，b46-b51 共27 passed --noconftest（高载标注，终态 CI）。
- [x] sync 双入口一致；形状不动（纯轮询逻辑）。
- [ ] 未验如实：真浏览器长开 CPU/网络实测（本地 Chromium 策略拦，待 CI artifact/浏览器恢复，不假装）；英文模式 i18n 250ms 全页扫描隐藏空转残留（islands 构建链，待重建批）；Windows/GPU；Hughes 视觉验收。

## 第二十四批 beauty6-b52 英文 i18n 隐藏空转（2026-12-27）
- [x] 真缺陷修（30类 长开性能，b51 明示残留）：英文模式 250ms 全页 DOM 翻译扫描页面隐藏时仍空转。修 i18n.ts 唯一源跳隐藏 tick（不杀定时器）+ visibilitychange 回页立即补应用不见中文闪帧；islands 重建注入（配额 Errno122 中断 secondary 构建，已还原截断文件，calendar/boot/living3d 未重建如实）；守卫 test_beauty6_b52_i18n_hidden 先红3后绿。
- [x] sync 双入口 md5 一致 + build:sw；形状不动（纯扫描逻辑）。
- [ ] 未验如实：真浏览器长开 CPU 实测/截图（Chromium 策略拦，待 CI artifact/软件渲染，不假装）；Windows/GPU；Hughes 视觉验收。


## 第二十五批 beauty6-b53 吉祥物凡出现处真状态动收尾（2026-12-27）
- [x] 逐处核：左栏/聊天头/手机/右区/Living/开机/3D 原已动；mascot-3d 岛侧+host-wire 宿主接线后，本批补团队电脑行、资料选择器预览、idle呼吸、reduced-motion全停；守卫先红3后绿；形状不动。
- [ ] 未验如实：真浏览器截图（无本地浏览器二进制，待 CI artifact）；真后端事件；Windows/GPU/托盘；Hughes视觉验收。

## 第二十六批 beauty6-b54 全局快捷键 IME/长按守卫（2026-12-27）
- [x] 真缺陷修（30类 快捷键/搜索/无障碍）：Ctrl+K/?、点聊组合键、tap-card 回车/空格三处宿主 keydown 无 isComposing/repeat 守卫，中文输入法组字或长按会误开搜索/快捷键/点聊、重复激活卡片。修三处跳组字与 auto-repeat；守卫 test_beauty6_b54_shortcut_ime 先红3后绿4，b50-b54 共19 passed --noconftest（高载标注，终态 CI）；双入口 md5 一致；形状不动。
- [ ] 未验如实：真浏览器截图/真 IME 实测（本地无浏览器二进制，待 CI artifact/软件渲染，不假装）；Windows/GPU；Hughes 视觉验收。

## 第二十七批 beauty6-b55 宿主 Esc IME 守卫（2026-12-27）
- [x] 真缺陷修（30类 快捷键/无障碍，b54 残留）：三处宿主 Esc 处理（菜单/抽屉/弹窗一并收、分屏打印关闭、返回上一级）无 isComposing/repeat 守卫，中文输入法组字按 Esc 取消选词会误关界面/误返回丢输入上下文。修三处跳组字与长按重复；守卫 test_beauty6_b55_esc_ime 先红3后绿4，b50-b55 共23 passed --noconftest（高载标注，终态 CI）；双入口 md5 一致+build:sw；形状不动。
- [ ] 未验如实：真浏览器截图/真 IME 实测（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；岛侧 Esc 处理（React 岛内）未在本批改，如实标残留；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b55 host Escape IME/repeat guards only, shape unchanged.

## 第二十八批 beauty6-b56 岛侧 Esc IME 守卫（2026-12-27）
- [x] 真缺陷修（30类 快捷键/无障碍，b55 残留）：七处岛侧 Esc 处理（a11y 菜单/快捷键窗、命令面板、composer 队列/@提及、消息反应、手机菜单、确认弹窗、分屏打印）无 isComposing/repeat 守卫，中文输入法组字按 Esc 取消选词会误关岛丢输入上下文。修七处跳组字与长按重复（菜单/面板/@提及方向键长按移动保留）；守卫 test_beauty6_b56_island_esc_ime 先红2后绿，b50-b56 共26 passed --noconftest（高载标注，终态 CI）；islands 重建注入+双入口 md5 一致+build:sw；形状不动。
- [ ] 未验如实：真浏览器截图/真 IME 实测（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b56 island Escape IME/repeat guards only, shape unchanged.

## 第二十九批 beauty6-b57 输入回车 IME 守卫（2026-12-27）
- [x] 真缺陷修（30类 快捷键/无障碍，b54-b56 残留）：八处文本输入回车提交（提醒编辑/文件改名/文件搜索/配对码/创建描述/房间发送/会话搜索/终端命令）无 isComposing 守卫，中文输入法组字按回车确认选词会误提交半截文本（org-stage 发送已有守卫为先例）。修八处跳组字、普通回车照常提交；守卫 test_beauty6_b57_enter_ime 先红1后绿3，b5x 守卫共35 passed --noconftest（高载标注，终态 CI）；islands 重建注入+双入口 md5 一致+build:sw；形状不动。
- [ ] 未验如实：真浏览器截图/真 IME 实测（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b57 Enter-submit IME composing guards only, shape unchanged.

## 第三十批 beauty6-b58 岛侧卡片键盘守卫（2026-12-27）
- [x] 真缺陷修（30类 快捷键/无障碍，b54 残留）：六处岛侧卡片键盘激活（技能常用/技能卡/已安装/工具、电脑区展开、空间卡）无长按 repeat 守卫，长按回车/空格重复开详情/展开闪烁；卡内开关/按钮/下拉按键冒泡误开详情。修六处跳 repeat 且只认卡片自身焦点（target===currentTarget）；守卫 test_beauty6_b58_card_key 先红后绿；islands 重建注入+双入口 md5 一致+build:sw；形状不动。
- [ ] 未验如实：真浏览器截图/真键盘实测（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b58 island card keyboard repeat/nested guards only, shape unchanged.

## 第三十一批 beauty6-b59 弹窗防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 派活/审批/连接）：连接应用/技能两岛弹窗 run(promise) 先求值 bridge 调用、无 busy 禁用，双击添加/连接/撤销/启用/删除/保存重复发变更（重复账号/技能/MCP、双撤销双启用）。修 run 改 thunk+busyRef 重入丢弃，十处提交按钮 disabled={busy}；守卫 test_beauty6_b59_modal_busy 先红3后绿，b5x 守卫共42 passed --noconftest（高载标注，终态 CI）；secondary islands 重建（借 fix-b2 node_modules symlink 已撤）+双入口同步+build:sw；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b59 modal double-submit busy guards only, shape unchanged.

## 第三十二批 beauty6-b60 日历变更防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 日历/派活，b59 残留同类）：日历岛变更键（新建日程/CalDAV同步/保存整理/确认删除/导入.ics）岛+宿主双无在途守卫，宿主 calendarBridge 每点直发异步调用，双击新建重复日程、双击保存整理重复建跟进任务。修宿主唯一权威 calInFlight：变更 act 在途重入丢弃+人话提示、settle 释放，只读 act 不拦；守卫 test_beauty6_b60_calendar_busy 先红2后绿，b5x+b60 守卫回归 --noconftest（高载标注，终态 CI）；sync 双入口 md5 一致+build:sw；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b60 calendar mutating-act in-flight guards only, shape unchanged.

## 第三十三批 beauty6-b61 任务变更防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 派活，b59/b60 残留同类）：任务行/市场/看板变更键（重试/接管/确认取消/认领/自动派工/建发送审批/改派/改状态/批量取消）岛+宿主双无在途守卫，宿主 taskBridge 每点直发异步调用，双击重试任务重跑两次、双击建发送审批出重复审批、双击认领竞态。修宿主唯一权威 taskInFlight：按 act+目标键重入丢弃+人话提示、settle 释放，批量取消在途防重新武装确认，改派/改状态同目标重复丢弃报已在途不回滚看板；派任务/外部请求登记/工作流保存岛侧已有 busy 不重做，只读详情不拦；新文案 en.json/en-dict 配套；守卫 test_beauty6_b61_task_busy 先红2后绿，b5x+b6x 守卫共60 passed --noconftest（高载标注，终态 CI）；node --check 宿主脚本过；sync 双入口 md5 一致+build:sw+build:en-dict（借 fix-b2 node_modules symlink 已撤）；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b61 task mutating-act in-flight guards only, shape unchanged.

## 第三十四批 beauty6-b62 知识库操作防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 文件/知识，b59-b61 残留同类）：知识岛普通键已 disabled=busy，但文件上传/导入 label 未禁，宿主 knRun 只设 st.kn.busy 从不检查，双选文件或在途重入会重复入库任务/企业文档/企业记忆/导出授权/分类/导入。修宿主唯一权威 knRun 在途重入丢弃+人话提示、settle 既有清 busy 释放；新文案 en.json/en-dict 配套；守卫 test_beauty6_b62_knowledge_busy 先红1后绿，b5x+b6x 守卫共63 passed --noconftest（高载标注，终态 CI）；sync 双入口 md5 一致+build:sw+build:en-dict（借 fix-b2 node_modules symlink 已撤）；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b62 knowledge act in-flight guard only, shape unchanged.

## 第三十五批 beauty6-b63 工具簇操作防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 文件/经营/生活，b59-b62 残留同类）：officeRun/dataRun/lifeRun/f16Run/intelRun 五处宿主 Run 助手全无 busy 状态，双击变更键（加批注/建签台账/登记监视/记录快照/建行程/录报价/设预算/加健康提醒/建撤销会话与钥匙/追加审计/加经验候选）每点直发异步调用重复执行。修五处唯一权威在途重入丢弃+人话提示、settle 双路清 busy 释放，fn 同步抛错改落失败文案不逃逸点击处理；新文案 en.json/en-dict 配套；守卫 test_beauty6_b63_cluster_busy 先红2后绿，b5x+b6x 守卫共66 passed --noconftest（高载标注，终态 CI）；sync 双入口 md5 一致+build:sw+build:en-dict（借 fix-b2 node_modules symlink 已撤）；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b63 cluster act in-flight guards only, shape unchanged.

## 第三十六批 beauty6-b64 审批/会话/共享话题防双击重复提交（2026-12-27）
- [x] 真缺陷修（30类 审批/聊天，b59-b63 残留同类）：permDecideApproval 全无在途状态，双击批准或先批后拒竞态发两次决定；会话五键（改名/删除/压缩/撤回/结束）与共享话题三键（创建/发言/交接）只设 busy 从不检查，岛重渲禁用前第二点重复变更（重复话题/发言、双撤回）。修宿主唯一权威在途重入丢弃+人话提示、settle 双路释放；新文案 en.json/en-dict 配套；守卫 test_beauty6_b64_decide_busy 先红3后绿，b5x+b6x 守卫共70 passed --noconftest（高载标注，终态 CI）；sync 双入口 md5 一致+build:sw+build:en-dict（借 fix-b2 node_modules symlink 已撤）；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b64 approval/session/room mutating-act in-flight guards only, shape unchanged.

## 第三十七批 beauty6-b65 连接模型防双击重复提交+供应商删除确认（2026-12-27）
- [x] 真缺陷修（30类 连接模型，b59-b64 残留同类）：供应商卡片十余键（编辑/添加模型/启停模型/删除模型/测试连接/发现模型/启停供应商/删除供应商/设默认/设备用/保存归属/刷新订阅授权）岛无禁用、宿主无在途检查，双击重复变更（重复模型、双删除、启停与默认竞态）；删除供应商无确认（删除模型有）。修宿主唯一权威 mhOnce 按动作+目标重入丢弃+人话提示、settle 双路释放，删除/归属先查 busy 再确认，供应商删除补确认；新文案 en.json/en-dict 配套；守卫 test_beauty6_b65_model_busy 先红4后绿，b5x+b6x 守卫共75 passed --noconftest（高载标注，终态 CI）；内联脚本 node --check 38 段全过；sync 双入口 md5 6ad3468c 一致+build:sw+build:en-dict（借 fix-b2 node_modules symlink 已撤）；形状不动。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium 策略拦，待 CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes 视觉验收。
NO-VISUAL-CHANGE: beauty6-b65 connect-model mutating-act in-flight guards + provider-delete confirm only, shape unchanged.

## 第三十八批 beauty6-b67 186样总清单登记+确认框单例防双击叠框（2026-12-27）
- [x] 登记：Hughes批准186样总清单定版（美化70+逻辑58+功能43+底子15）docs/MASTER-186-CHECKLIST-20261227.md逐样打勾，美化001-006[~]对比待点头、其余[ ]未核销，无一冒充已做；b66为70样登记批（无界面改动）。
- [x] 真缺陷修（逻辑不合理#2双击重复/#15手滑连点）：window.inlineConfirm无单例守卫，双击设置变更键叠两层确认框，先后确认可重复执行（备份/例行手动跑等确认后才查busy）。修唯一权威单例：已开确认时第二次直接resolve(false)，done/挂载抛错双路清旗；形状不动。守卫test_beauty6_b67_master186先红1后绿（--noconftest高载标注，终态CI）。
- [ ] 未验如实：真浏览器双击实测/截图（本地无浏览器二进制/Chromium策略拦，待CI artifact/软件渲染，不假装）；真后端/真账号；Windows/GPU；Hughes对按钮第一梯队对比点头未到，未全站换。
NO-VISUAL-CHANGE: beauty6-b67 master-186 registry + single-instance inline confirm only, shape unchanged.
