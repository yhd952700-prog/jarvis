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
