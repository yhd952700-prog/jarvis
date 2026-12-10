/* Jarvis i18n overlay — F3 (Season 3 fix card F3, scope-capped).
   Bilingual (zh/en) dictionary + translation engine for the KEY surfaces
   only: login / first-run wizard, topbar, left rail + sidebar nav,
   Boss panel (classic hub + future "我的空间"), chat area, approval
   cards, and the no-Key guidance. The other 27+ surfaces are explicitly
   OUT of scope for this card (full i18n is deferred to the A3 frontend
   alignment, per the spec card).

   How it works:
   - This asset is loaded by both theme overlays (jarvis-theme.js and
     jarvis-future-theme.js inject it once, guarded). It never rebuilds
     or touches the wb dist bundle.
   - Language: localStorage "jarvis.lang.v1" (same style as
     jarvis.theme.mode.v1). Default is Chinese (Wave 2 P1-6: 默认中文；
     已存选择仍优先，切换按钮仍可切英文）。
   - In English mode a MutationObserver re-applies translation after
     every DOM change, so dynamically rendered surfaces (approval
     cards, chat rows, toasts) are followed. Matching is exact
     whole-text against the dictionary (plus a few anchored patterns
     for counted strings), anchored to leaf text nodes — user content
     (chat messages the owner typed, Bot names, group names) is never
     a dictionary key and is left alone.
   - Brand: E12 changed the F3 rule for 贾维斯 only — in EN mode it
     renders as "Jarvis" (DICT key), so core pages carry no Chinese
     residue. 鎏灏環球 stays as-is (no core-page occurrence).
   Login-surface copy provenance (checked for F3): the visible login
   and wizard strings live in the wb dist JS itself, not in any
   backend response, so the overlay route covers them and no backend
   change is needed. */
(function () {
  "use strict";
  if (window.__jarvisI18nLoaded) return;
  window.__jarvisI18nLoaded = true;

  var LANG_KEY = "jarvis.lang.v1";

  /* ================= dictionary: zh -> en (key surfaces only) ===== */
  var DICT = {
    /* ---- login / first-run wizard ---- */
    "登录凭据": "Login credentials",
    "未配置（无法登录）": "Not configured (sign-in unavailable)",
    "已配置": "Configured",
    "可登录账号": "Sign-in accounts",
    "当前形态": "Current form",
    "网页版": "Web",
    "运行载体": "Runtime",
    "浏览器": "Browser",
    "会话有效期": "Session lifetime",
    "你的 AI 工作台，随身带着走。": "Your AI workbench, wherever you go.",
    "登录": "Sign in",
    "创建账户": "Create account",
    "创建本机账号": "Create local account",
    "账号": "Account",
    "密码": "Password",
    "记住我（在已安装的桌面端 / 手机端保持登录）": "Remember me (stay signed in on the installed desktop / mobile app)",
    "忘记密码": "Forgot password",
    "请输入账号": "Enter your account",
    "请输入密码": "Enter your password",
    "显示密码": "Show password",
    "隐藏密码": "Hide password",
    "登录或创建账户": "Sign in or create an account",
    "当前以网页版形态打开": "Opened as the web version",
    "下载 Windows 桌面版（前往发布页）": "Download the Windows desktop app (opens the release page)",
    "下载 Windows 桌面版": "Download the Windows desktop app",
    "下载桌面版": "Download desktop app",
    "方舟反应堆": "Arc Reactor",
    "首次使用 · 初始化本机": "First run · Set up this machine",
    "这台机器还没有账号。先创建你的账号，创建好会给你一份恢复材料，请收好。": "This machine has no account yet. Create your account first — you will get recovery material to keep safe.",
    "显示名（可选）": "Display name (optional)",
    "确认密码": "Confirm password",
    "同时配置模型 Key（可选，可跳过，之后也能补）": "Also set up a model key (optional — skip now and add it later)",
    "创建并进入系统": "Create account & enter",
    "字母或数字，如 jarvis": "Letters or digits, e.g. jarvis",
    "界面上显示的名字": "The name shown in the interface",
    "至少 8 位，建议 12 位以上": "At least 8 characters, 12+ recommended",
    "我是贾维斯，查资料、写东西、记个事、建个 Bot，一句话就行。先花一分钟把这台机器设置好。": "I'm Jarvis — look things up, write, remember things, build a Bot, all in one sentence. Take a minute to set up this machine first.",
    "账号已就绪。下面是恢复码（只显示这一次）": "Your account is ready. Here is your recovery code (shown only once)",
    "换机或忘记密码时用它重置本账号的密码。请复制/下载后保存到离线介质， 不要截图发到聊天工具。": "Use it to reset this account's password on a new machine or if you forget it. Copy or download it to offline storage — never screenshot it into a chat app.",
    "复制恢复码": "Copy recovery code",
    "下载恢复材料": "Download recovery material",
    "我已保存": "I've saved it",
    "请把恢复材料抄在纸上或存进手机备忘录收好，不要截图发微信。": "Write the recovery material on paper or keep it in your phone notes — never screenshot it into a chat app.",
    "还没有设置登录密码，目前任何人都无法登录。请为需要登录的账号设置密码。": "No sign-in password has been set yet, so nobody can sign in. Set a password for the account that needs to sign in.",
    "请按页面提示完成首次设置：创建初始账号后即可登录。": "Follow the on-screen steps to finish first-time setup: create the initial account, then you can sign in.",
    "同意以同一账号在桌面端、网页版与手机端登录 —— 三端共用同一会话， 权限判断始终在服务端完成。": "One account signs in on desktop, web and mobile — all three share one session, and permission checks always happen on the server.",
    "登录即代表同意以同一账号在各端使用。": "Signing in means you agree to use the same account on every device.",
    "你已退出登录": "You have signed out",
    "返回登录": "Back to sign in",
    /* ---- R1 G6: console-src login / wizard strings (A3 faces) ---- */
    "状态": "Status",
    "已登记账号": "Registered accounts",
    "欢迎回来": "Welcome back",
    "这台机器还没有机主账号。先在右侧创建本机账号，创建好即可直接登录进入。": "This machine has no owner account yet. Create the local account on the right first — you can sign in as soon as it is created.",
    "这台机器还没有账号。创建的第一个账号就是机主账号，创建后直接进入系统。": "This machine has no account yet. The first account you create becomes the owner account and enters the system right away.",
    "首次使用，创建本机账号": "First run — create the local account",
    "我已保存，进入工作台": "Saved — enter the workbench",
    "恢复码（只显示这一次，请离线保存）：": "Recovery code (shown only once — keep it offline):",
    "本机账号已创建。下面是恢复码，只显示这一次，请离线保存；保存好后点「进入工作台」。": "Local account created. Below is your recovery code — shown only once, so keep it offline. After saving it, choose “Saved — enter the workbench”.",
    "登录未成功，请检查账号和密码后再试。": "Sign-in failed. Check your account and password and try again.",
    "登录状态已失效，请重新登录。": "Your session has expired. Please sign in again.",
    "创建账户未成功，请稍后再试。": "Account creation failed. Please try again later.",
    "注册已提交，请等待批准，批准后即可登录。": "Registration submitted. Please wait for approval — you can sign in once approved.",
    "创建本机账号未成功，请稍后再试。": "Local account creation failed. Please try again later.",
    "正在打开贾维斯…": "Opening Jarvis…",
    "正在打开…": "Opening…",
    "欢迎使用贾维斯": "Welcome to Jarvis",
    "先确认你的时区，这样提醒和安排的时间才准确。": "Confirm your time zone first, so reminders and schedules use the right time.",
    "完成，进入工作台": "Done — enter the workbench",
    "时区": "Time zone",
    "保存时区": "Save time zone",
    "已保存": "Saved",
    "保存未成功，请稍后再试": "Saving failed. Please try again later.",
    "读取中…": "Loading…",
    /* ---- shell / topbar ---- */
    "跳到主内容": "Skip to main content",
    "跳到搜索": "Skip to search",
    "主导航": "Main navigation",
    "导航范围": "Navigation scope",
    "搜索当前页面": "Search this page",
    "搜索任务 / 员工 / 数据…": "Search tasks / people / data…",
    "本地服务未连接": "Local service not connected",
    "本地服务已连接": "Local service connected",
    "未来": "Future",
    "经典": "Classic",
    "安静": "Quiet",
    "安静 · 开": "Quiet · On",
    "切换主题": "Switch theme",
    "退出登录": "Sign out",
    "全局搜索": "Global search",
    "左栏": "Left panel",
    "右边栏": "Right panel",
    "收起右边栏": "Collapse right panel",
    "底部导航": "Bottom navigation",
    "更多入口": "More",
    "首页": "Home",
    "通知": "Notifications",
    "暂无通知": "No notifications",
    /* ---- sidebar nav + Boss panel (labels are display copy; the
       overlays' nav targets stay Chinese internally and are matched
       bilingually — see findNavItem in both theme files) ---- */
    "操作台": "Console",
    "企业总览": "Operations Overview",
    "运行总览": "Operations Overview",
    "任务中心": "Task Center",
    "待办审批": "Approvals",
    "工作区文件": "Workspace Files",
    "我的文件": "My Files",
    "知识中心": "Knowledge Center",
    "知识": "Knowledge",
    "系统设置": "Settings",
    "设置": "Settings",
    "账号与成员": "Accounts & Members",
    "我的账号与安全": "My Account & Security",
    "数据与备份": "Data & Backup",
    "备份与迁移": "Backup & Migration",
    "关于与隐私": "About & Privacy",
    "系统状态与诊断": "System Status & Diagnostics",
    "系统状态": "System Status",
    "能力中心": "Capabilities",
    "办公室": "Office",
    "任务": "Tasks",
    "提醒": "Reminders",
    "全部任务与审计": "All Tasks & Audit",
    "成员与权限": "Members & Permissions",
    /* E17 团队工作区控制台新串（Wave 4 C 线） */
    "保存权限": "Save permissions",
    "还没有直接成员。": "No direct members yet.",
    "当前权限：": "Current permissions:",
    "角色预设（仅供参考）": "Role presets (reference only)",
    "没有需要变更的权限。": "No permission changes needed.",
    "先选一位成员。": "Pick a member first.",
    "新建成员": "New member",
    "查看角色": "View roles",
    "审批授权": "Approval Grants",
    "审批签发": "Approval Issuing",
    "主机命令白名单": "Host Command Allowlist",
    "安装自检": "Install Self-Check",
    "生产预检": "Production Preflight",
    "自改确认": "Self-Change Review",
    "我的工作空间": "My Workspace",
    "干活": "Working",
    "本事": "Skills",
    "管理": "Management",
    "高级": "Advanced",
    "高级 · 点开": "Advanced",
    "高级 · 收起": "Advanced",
    "说明 · 点开看": "Notes · Expand",
    "说明 · 收起": "Notes · Collapse",
    /* ---- workbench left rail ---- */
    "工作台": "Workbench",
    "贾维斯聊天工作台：窄左栏、Bot 单聊、群聊、等你确认": "Jarvis chat workbench: narrow left rail, Bot chats, group chats, waiting for your confirmation",
    "在线": "Online",
    "还没有 Bot，只留贾维斯一个人。": "No Bots yet — just Jarvis.",
    "创建 Bot": "Create Bot",
    "新建 Bot": "New Bot",
    "新建分组": "New Group",
    "未分组": "Ungrouped",
    "群聊": "Group Chats",
    "新建群聊": "New Group Chat",
    "还没有群聊，点 ＋ 建一个": "No group chats yet — tap + to create one",
    "右键此处 · 新建分组": "Right-click here · New group",
    "长按新建分组": "Long-press to create a group",
    "我的 Bot": "My Bots",
    "你的工作台主脑 · 在线": "Your workbench brain · Online",
    "重命名分组": "Rename group",
    "删除分组": "Delete group",
    "分组已删除": "Group deleted",
    "（空分组 — 右键分组可重命名 / 删除）": "(Empty group — right-click the group to rename / delete)",
    /* ---- chat area ---- */
    "我是贾维斯，查资料、写东西、记个事、建个 Bot，一句话就行。": "I'm Jarvis — look things up, write, remember things, build a Bot, all in one sentence.",
    "帮我查一下今天的天气": "Check today's weather for me",
    "帮我写一封邮件": "Write an email for me",
    "记下来：明天早上提醒我开会": "Note it down: remind me about the meeting tomorrow morning",
    "建一个帮我管账的 Bot": "Build me a Bot that keeps my books",
    "知道了": "Got it",
    "接着昨天的": "Continue from yesterday",
    "🕘 接着昨天的": "🕘 Continue from yesterday",
    "发送": "Send",
    "按住说话": "Hold to talk",
    "🎤 按住说话": "🎤 Hold to talk",
    "按 住 说 话": "HOLD TO TALK",
    "正 在 聆 听": "LISTENING",
    "我 在 呢，请 说": "I'M HERE — GO AHEAD",
    "正 在 识 别": "TRANSCRIBING",
    "思 考 中": "THINKING",
    "正 在 播 报": "SPEAKING",
    "默认音色": "Default voice",
    "这台浏览器还没读到朗读声音（读消息时会试浏览器声音，读不出改走本地服务）。": "This browser has no speech voice yet (playback will try the browser voice first, then the local service).",
    "语速、音量在设置 → 语音对话里调": "Adjust speed and volume in Settings → Voice chat",
    "文件拖进来直接发 · 换 Bot 不丢话 · Ctrl+K 找东西 · Ctrl+J 喊贾维斯": "Drop files in to send · Switching Bots keeps the chat · Ctrl+K to search · Ctrl+J to call Jarvis",
    "跟贾维斯说一句话…": "Say something to Jarvis…",
    "跟贾维斯聊天": "Chat with Jarvis",
    "跟贾维斯说话": "Talk to Jarvis",
    "这页的说明": "About this page",
    "添加附件或教贾维斯做事": "Add an attachment or teach Jarvis something",
    "朗读音色": "Speech voice",
    "接着昨天的，继续昨天的会话": "Continue yesterday's session",
    "引用": "Quote",
    "撤回": "Recall",
    "编辑": "Edit",
    "☆ 收藏": "☆ Favorite",
    "复制": "Copy",
    "存下来": "Save",
    "记一句": "Save note",
    "朗读": "Read aloud",
    "等你确认": "Waiting for your confirmation",
    "要你拍板": "Needs your decision",
    "等你拍板": "Needs your decision",
    /* ---- no-Key guidance ---- */
    "还没有配置模型，请先配置模型密钥。请到「系统设置 → 模型与 Key」填写密钥并选择模型服务，然后重新发送这条消息。": "No model is configured yet. Go to “Settings → Models & Keys”, enter a key and pick a model service, then resend this message.",
    "还没有配置模型": "No model is configured yet",
    "请先配置模型密钥": "Please configure a model key first",
    "未配置模型": "No model configured",
    "去填 Key": "Add a Key",
    /* ---- approval cards (buttons / states) ---- */
    "批准": "Approve",
    "同意": "Agree",
    "确认执行": "Confirm & Run",
    "通过": "Approve",
    "拒绝": "Reject",
    "放行": "Allow",
    "已批准": "Approved",
    "已拒绝": "Rejected",
    "确定": "OK",
    "取消": "Cancel",
    /* ---- right panel / future-theme space ---- */
    "数据": "Data",
    "我的空间": "My Space",
    "空间": "Space",
    "今日小结": "Today's Summary",
    "今日小结还没出来：早上 8 点推今天待办。": "Today's summary isn't out yet: today's to-dos arrive at 8 AM.",
    "今天的待办汇总：\n今天没有待办。": "Today's to-dos:\nNothing due today.",
    "贾维斯的电脑": "This Computer",
    "电脑操作": "Computer Control",
    "电脑操作状态加载中……": "Loading computer control status……",
    "这台电脑不是 Windows，电脑操控不可用（电脑操控只能在 Windows 上用）。": "This computer isn't Windows — computer control is unavailable (Windows only).",
    "收起 ›": "Collapse ›",
    "收起": "Collapse",
    "查资料": "Look up",
    "写邮件": "Write email",
    "建 Bot": "Build a Bot",
    "初始化表单在窄窗口下会被收起：把窗口拉宽到 768px 以上后刷新本页，即可在此创建账号；也可以在桌面端完成初始化。": "The setup form is hidden in narrow windows: widen the window to 768px or more and refresh this page to create your account here, or finish setup in the desktop app instead.",
    "首次初始化需在这台电脑的桌面端完成，完成后回此页登录。": "First-time setup must be completed in the desktop app on this computer. Come back to this page to sign in afterwards.",
    /* ---- R5 Fix-C (B-01 18 条 + B-12 toast + B-08 术语 + R5-17/R5-18/R5-23 新串) ---- */
    "日常安排": "Daily schedule",
    "切换未来外观": "Switch to Future look",
    "切换经典外观": "Switch to Classic look",
    "欢迎使用贾维斯。直接在下方输入你想办的事即可。": "Welcome to Jarvis. Type what you'd like to get done below.",
    "你好，我是贾维斯。有什么需要我帮忙的，直接说就行。": "Hi, I'm Jarvis. Just tell me what you need.",
    "语音": "Voice",
    "语音输入": "Voice input",
    "输入你想办的事…": "Type what you'd like to get done…",
    "输入消息": "Type a message",
    "添加": "Add",
    "帮助": "Help",
    "关闭": "Close",
    "回贾维斯主页": "Back to Jarvis home",
    "贾维斯主页 · 聊天主入口": "Jarvis home · main chat entry",
    "我": "Me",
    "正在思考…": "Thinking…",
    "已批准。": "Approved.",
    "已拒绝。": "Declined.",
    "已驳回。": "Rejected.",
    "驳回": "Reject",
    "待批": "Pending",
    "已过期": "Expired",
    "打印": "Print",
    "刷新": "Refresh",
    "返回工作台": "Back to workbench",
    "上传": "Upload",
    "上传文件": "Upload file",
    "选择文件": "Choose file",
    "上传成功": "Upload complete",
    "上传未成功，请稍后重试": "Upload failed. Please try again later.",
    "搜索知识": "Search knowledge",
    "已复制": "Copied",
    "复制失败，请手动复制": "Copy failed — please copy it manually",
    "加载更多": "Load more",
    "没有更多消息": "No more messages",
    "用量": "Usage",
    "每个助手的成本": "Cost per assistant",
    "Bot 创建仍用原生流程 — 本主题只接管分组的页面层展示": "Bot creation still uses the native flow — this theme only restyles the group display",
    "到右侧「新建技能」就能装第一个技能": "Open “New skill” on the right to install your first skill",
    "这台机器上没找到可用的语音入口（真机语音钮未渲染、浏览器也不支持语音识别）": "No usable voice entry was found on this machine (the real voice button didn't render and the browser doesn't support speech recognition)",
    "「我的空间」还没加载出来，请稍后再点一次": "“My Space” hasn't loaded yet — try again in a moment",
    /* ---- E12 (Wave 3): core-page coverage: Workbench / Approvals / TasksAudit / Overview / Settings + DataView labels + nav titles ---- */
    "+ 新建 Bot": "+ New Bot",
    "10 分钟": "10 minutes",
    "15 分钟": "15 minutes",
    "30 分钟": "30 minutes",
    "5 分钟": "5 minutes",
    "5 分钟内到期": "Expires within 5 minutes",
    "60 分钟": "60 minutes",
    "Agent 选择": "Agent",
    "Bot 名字": "Bot name",
    "Bot 头像": "Bot avatar",
    "JARVIS 吉祥物": "JARVIS mascot",
    "Jarvis · 贾维斯": "Jarvis",
    "Library 未接文件源，本期只留占位，不编造文件列表。": "Library has no file source connected — placeholder only for now; no file list is fabricated.",
    "· 已置顶": "· Pinned",
    "「以后都允许」立下的规则：同类请求以后自动放行。撤销后不再自动放行。": "Rules created by “Always allow”: similar requests are auto-approved from now on. Revoking stops the auto-approval.",
    "一句话介绍这个 Bot": "Describe this Bot in one line",
    "上传未成功": "Upload failed",
    "上传附件": "Upload attachment",
    "下载唤醒词模型": "Download wake-word model",
    "不可撤销": "Irreversible",
    "主机健康": "Host health",
    "事件": "Event",
    "云": "Cloud",
    "产出": "Outputs",
    "仅机主可修改闲置超时。": "Only the owner can change the idle timeout.",
    "仅这一次": "Just this once",
    "今日产出": "Today's outputs",
    "今日用量": "Today's usage",
    "以后都允许": "Always allow",
    "例行程序": "Routines",
    "保存": "Save",
    "保存未成功，请稍后重试": "Couldn't save — please try again later",
    "保存设置": "Save settings",
    "停止监听": "Stop listening",
    "健康检查未就绪": "Health check not ready",
    "先给 Bot 起个名字。": "Give your Bot a name first.",
    "六边": "Hexagon",
    "共享话题": "Shared thread",
    "关闭审批中心": "Close approvals",
    "关闭联网检索": "Turn off web research",
    "关闭详情": "Close details",
    "内容": "Content",
    "再写一句这个 Bot 的角色（它是干什么的）。": "Add one line about what this Bot does.",
    "分组": "Group",
    "分组名字": "Group name",
    "创建中…": "Creating…",
    "创建你的第一个 AI Bot": "Create your first AI Bot",
    "创建时间": "Created",
    "删除 Bot": "Delete Bot",
    "删除后，这个 Bot 的聊天记录与记忆会一并清除，其他 Bot 不受影响。此操作不可恢复。": "Deleting removes this Bot's chat history and memory together; other Bots are unaffected. This can't be undone.",
    "到期时间": "Expires",
    "剩余秒数": "Seconds left",
    "助手": "Assistant",
    "助手编号": "Assistant ID",
    "历史记录": "History",
    "原因": "Reason",
    "去例行程序页": "Go to Routines",
    "去填访问凭据": "Fill in access credentials",
    "去模型管理": "Go to model management",
    "去用量与成本": "Go to usage & cost",
    "去系统状态": "Go to system status",
    "去账号与安全": "Go to account & security",
    "去配 Key": "Configure a Key",
    "取消置顶": "Unpin",
    "可由你处理": "Actionable by you",
    "名字不能为空。": "Name can't be empty.",
    "名称": "Name",
    "名称与角色必填，其余可选；高级配置（模型、提示词、记忆、知识库、工具、技能）在 Bot 设置里按需配。": "Name and role are required; the rest is optional. Advanced settings (model, prompt, memory, knowledge, tools, skills) live in the Bot's settings.",
    "否": "No",
    "命中常驻规则": "Matched standing rule",
    "命中常驻规则：": "Matched standing rule: ",
    "品红": "Magenta",
    "回工作台": "Back to workbench",
    "团": "Blob",
    "在本页的模型管理中填写与更换密钥。": "Fill in and rotate keys in model management on this page.",
    "备份与恢复": "Backup & restore",
    "备注": "Note",
    "外观": "Appearance",
    "头像形状": "Avatar shape",
    "头像颜色": "Avatar color",
    "字节": "bytes",
    "定义它的角色，让它成为你的专属 AI 助手。": "Define its role and make it your own AI assistant.",
    "审批中心": "Approvals",
    "审批编号": "Approval ID",
    "导出审计": "Export audit log",
    "导出未成功": "Export failed",
    "导出记录": "Export history",
    "小结": "Summary",
    "局域网与远程访问": "LAN & remote access",
    "屋": "House",
    "已上锁": "Locked",
    "已作废": "Superseded",
    "已关闭（设为 0 即关闭）": "Off (set to 0 to disable)",
    "已启用": "Enabled",
    "已截断": "Truncated",
    "已批准（仅这一次）": "Approved (just this once)",
    "已批准（仅这一次）。": "Approved (just this once).",
    "已批准（以后都允许，已立常驻规则）": "Approved (allowed from now on — standing rule created)",
    "已批准（以后都允许，已立常驻规则）。": "Approved (allowed from now on — standing rule created).",
    "已批准，并立了常驻规则。": "Approved, and a standing rule was created.",
    "已提交": "Submitted",
    "已收到。": "Received.",
    "已登记指纹": "Fingerprint enrolled",
    "已设密码": "Password set",
    "已锁定，刷新后见锁屏": "Locked — you'll see the lock screen after refresh",
    "帮我准备今天的晨间简报": "Prepare this morning's briefing",
    "常驻监听已关闭": "Always-on listening off",
    "常驻监听已开启": "Always-on listening on",
    "常驻规则": "Standing rules",
    "底栏导航": "Bottom navigation",
    "开关关闭后立即生效，无需重启。开启前请先看下面的出站说明（由后端实时返回，与登记表同源）；完整出站清单见“关于与隐私”页。环境变量强制覆盖时，以环境变量为准，界面开关改了也不生效。": "Changes take effect immediately — no restart needed. Before turning it on, read the egress note below (returned live by the backend, same source as the registry); the full egress list is on the “About & privacy” page. When an environment variable forces a value, it wins and the switch here has no effect.",
    "开启联网检索": "Turn on web research",
    "开始监听": "Start listening",
    "归属账号": "Account",
    "录音文件": "Recording file",
    "待处理": "Pending",
    "待处理数量": "Pending count",
    "待审批": "Pending approval",
    "待确认": "Awaiting confirmation",
    "待确认提醒": "Reminders awaiting confirmation",
    "心": "Heart",
    "总览": "Overview",
    "总计": "Total",
    "成员": "Members",
    "成员账号": "Member account",
    "成本路由": "Cost routing",
    "我的员工": "My employees",
    "我的数据": "My data",
    "我这个月用了多少，成本是多少？": "How much did I use this month, and what did it cost?",
    "我：": "Me:",
    "所有等你拍板的请求都在这里，按运行与类型叠成一组一组，不用在对话里一条条翻。": "Every request waiting on your call lives here, grouped by run and type — no digging through chats.",
    "手动": "Manual",
    "打开 Bot 列表": "Open Bot list",
    "执行主机命令": "Run host command",
    "执行者": "Actor",
    "拒绝访问": "Access denied",
    "拖到此处：移出分组": "Drop here: remove from group",
    "持久化": "Persistent",
    "按回车发送 · Alt+N 新建 Bot · Ctrl+K 搜索 Bot": "Enter to send · Alt+N new Bot · Ctrl+K search Bots",
    /* E12: bare group prefixes (empty-list case renders the prefix alone). */
    "按可撤性：": "By reversibility: ",
    "按状态：": "By status: ",
    "按类型：": "By type: ",
    "按常驻规则处理待批": "Process pending by standing rule",
    "授予角色": "Grant role",
    "提交": "Submit",
    "搜索": "Search",
    "搜索 Bot": "Search Bots",
    "搜索 Bot…": "Search Bots…",
    "搜索聊天记录": "Search chat history",
    /* E13: chat-list aria-label (Workbench). */
    "聊天记录": "Chat history",
    "搜索记录": "Search history",
    "搜聊天记录…": "Search chat history…",
    "撤销": "Revoke",
    "操作": "Action",
    "收件箱": "Inbox",
    "收回角色": "Revoke role",
    "收起详情": "Collapse details",
    "改名": "Rename",
    "放行访问": "Allow access",
    "数量": "Count",
    "文件": "Files",
    "新 Bot": "New Bot",
    "新分组名字": "New group name",
    "新建分组…": "New group…",
    "新建第一个 Bot": "Create your first Bot",
    "方": "Square",
    "无到期时间": "No expiry",
    "日志": "Logs",
    "日期": "Date",
    "时间": "Time",
    "星": "Star",
    "是": "Yes",
    "显示名": "Display name",
    "暂无消息": "No messages yet",
    "暂时连不上，请稍后再试。也可以先去填好你的访问凭据后再回来。": "Can't connect right now — please try again later. You can also fill in your access credentials first.",
    "更新时间": "Updated",
    "有一件事需要你确认": "Something needs your confirmation",
    "未分类": "Uncategorized",
    "未成功，请稍后重试": "Failed — please try again later",
    "未知": "Unknown",
    "未读通知": "Unread notifications",
    "机主账号": "Owner account",
    "权限": "Permissions",
    "权限核查": "Permission check",
    "权限级别": "Permission level",
    "条数上限": "Row limit",
    "条目": "Entries",
    "来源": "Source",
    "查看待审批": "View pending approvals",
    "查看详情": "View details",
    "标题": "Title",
    "校验审计链": "Verify audit chain",
    "根账号": "Root account",
    "检查唤醒未成功，请稍后重试": "Wake-word check failed — please try again later",
    "检查唤醒状态": "Check wake-word status",
    "检查唤醒：请先选一段录音（说几遍“贾维斯”）。": "Wake-word check: pick a recording first (say “Jarvis” a few times).",
    "检查更新": "Check for updates",
    "棕": "Brown",
    "楔": "Wedge",
    "模型 Key": "Model keys",
    "模型与 Key": "Models & keys",
    "模型管理": "Model management",
    "模型选择": "Model",
    "橙": "Orange",
    "正在加载…": "Loading…",
    "正在工作的助手": "Assistants at work",
    "正在搜索…": "Searching…",
    "正常": "OK",
    "此 Bot 创建的文件和媒体将显示在此处。": "Files and media created by this Bot will show here.",
    "每日小结": "Daily digest",
    "没有匹配的记录。": "No matching records.",
    "没有可显示的内容。": "Nothing to show.",
    "没有待审批事项。": "Nothing pending approval.",
    "没有待批的请求。": "No pending requests.",
    "没有找到这个页面，它可能已被改名或移除。": "This page wasn't found — it may have been renamed or removed.",
    "治理面": "Governance",
    "添加附件": "Add attachment",
    "滴": "Teardrop",
    "灰": "Gray",
    "片": "Tablet",
    "版本": "Version",
    "状态变更": "Status change",
    "生效中": "Active",
    "用量与成本": "Usage & cost",
    "电脑": "Computer",
    "登录限流": "Sign-in rate limit",
    "登记时间": "Registered",
    "监听开关未成功，请稍后重试": "Couldn't toggle listening — please try again later",
    "确认删除": "Confirm delete",
    "确认删除 Bot": "Confirm deleting this Bot",
    "离席锁": "Idle lock",
    "移除": "Remove",
    "立即锁定": "Lock now",
    "等你处理": "Waiting on you",
    "策略评估": "Policy evaluation",
    "简介（可选）": "Bio (optional)",
    "简报与记忆": "Brief & memory",
    "管家": "Butler",
    "类型": "Type",
    "系统设置总览": "System settings overview",
    "紫": "Purple",
    "红": "Red",
    "结果": "Result",
    "绿": "Green",
    "编号": "ID",
    "置顶": "Pin",
    "联网检索": "Web research",
    "联网检索已关闭": "Web research off",
    "联网检索已开启": "Web research on",
    "联网检索未成功，请稍后重试": "Couldn't toggle web research — please try again later",
    "自动": "Auto",
    "自动操作": "Automatic actions",
    "自改审查": "Self-mod review",
    "芒": "Sparkle",
    "花": "Flower",
    "草": "Clover",
    "蓝": "Blue",
    "规则已撤销。": "Rule revoked.",
    "角色": "Role",
    "计数": "Count",
    "访问检查": "Access check",
    "该动作未注明补救方式，按不可撤销处理，批准前请先核对。": "No remedy is stated for this action, so it's treated as irreversible — please check before approving.",
    "详情": "Details",
    "详细信息": "Details",
    "语言": "Language",
    /* E14 (Wave 3): Memory page + MyData delete section. */
    /* E14: export-manifest copy (GET /v1/a3m/me/export). */
    "JSON + 易读文本": "JSON + readable text",
    "JSON + 易读文本（只要清单，不要内容）": "JSON + readable text (manifest only, no content)",
    "text+JSON（Markdown 易读文本）": "text+JSON (Markdown readable text)",
    "想完整搬到另一台机器（会话、目标、员工、模型 Key）请用命令行加密备份，不要用这个通用导出。": "To move everything to another machine (sessions, goals, employees, model keys), use the command-line encrypted backup — not this general export.",
    "文字类是易读文本（Markdown），结构是 JSON，不依赖贾维斯自己才能读的格式。": "Text is readable Markdown, structure is JSON — nothing here depends on a Jarvis-only format.",
    "本导出不含任何 Key、口令、恢复码与凭据；自定义模型地址整条剔除，见 GET 历史记录。": "This export contains no keys, passwords, recovery codes, or credentials; custom model URLs are removed entirely — see GET history.",
    /* E14: backend layer names (GET /v1/memory/layers). */
    "playbook（教出来的例行程序）": "playbook (routines you taught it)",
    "会话记忆": "Session memory",
    "决定规则（教一次，第二次自动执行）": "Decision rules (teach once, runs automatically the second time)",
    "长期记忆": "Long-term memory",
    "会话记忆、长期记忆、playbook 与决定规则分层存放；这里只列出你自己的记忆。整账号导出与删除在“我的数据”页。": "Session memory, long-term memory, playbooks, and decision rules live in separate layers; only your own memories are listed here. Whole-account export and deletion live on the “My data” page.",
    "全局": "Global",
    "决定规则": "Decision rules",
    "删除我的数据": "Delete my data",
    "删除未成功，请稍后重试": "Couldn't delete — please try again later",
    "删除本账号的全部个人数据：对话、记忆（含决定规则）、知识文档、员工、目标。不可逆，请先预览再确认。工作区文件、用量账本与审计事件不删除。": "Deletes all personal data on this account: conversations, memories (including decision rules), knowledge documents, employees, and goals. This is irreversible — preview first, then confirm. Workspace files, the usage ledger, and audit events are kept.",
    "单 Bot": "Single Bot",
    "只看我的": "Mine only",
    "含子树": "Include subtree",
    "导出 JSON": "Export JSON",
    "导出 Markdown": "Export Markdown",
    "导出我的数据": "Export my data",
    "导出未成功，请稍后重试": "Export failed — please try again later",
    "已删除。工作区文件、用量账本与审计事件按说明保留。": "Deleted. Workspace files, the usage ledger, and audit events are kept as stated.",
    "已遗忘该条记忆。": "That memory is forgotten.",
    "搜索记忆": "Search memories",
    "搜索记忆…": "Search memories…",
    "教一次，第二次自动执行（命中时在对话里自动带上）。": "Teach once; it runs automatically the second time (included in the chat when it matches).",
    "查看我的用量规则": "View my usage policy",
    "确认删除我的数据": "Confirm delete my data",
    "确认后立即执行，不可恢复。": "Runs immediately after confirming, and can’t be undone.",
    "确认遗忘？": "Forget this?",
    "记忆": "Memory",
    "记忆时间线": "Memory timeline",
    "记忆范围": "Memory scope",
    "还有更多记忆，搜索可缩小范围。": "There are more memories — search to narrow down.",
    "还没有决定规则。第一句话里交代的任务会写在这里。": "No decision rules yet. Tasks from your first message will be written here.",
    "还没有记忆。第一句话里交代的任务会写在这里。": "No memories yet. Tasks from your first message will be written here.",
    "这次删除会包含": "This deletion will include",
    "遗忘": "Forget",
    "遗忘未成功，请稍后重试": "Couldn't forget — please try again later",
    "预览删除范围": "Preview what will be deleted",
    "预览未成功，请稍后重试": "Couldn't preview — please try again later",
    /* E12: backend-rendered strings on core pages (DataView values / descriptions). */
    "HTTPS 更新清单 https://github.com/yhd952700-prog/YHD/releases/latest/download/release-manifest.json": "HTTPS update manifest https://github.com/yhd952700-prog/YHD/releases/latest/download/release-manifest.json",
    "Ollama（本地）": "Ollama (local)",
    "Vault（凭据库）": "Vault (credential store)",
    "sherpa-onnx KeywordSpotter（Zipformer KWS 3.3M，fp32）": "sherpa-onnx KeywordSpotter (Zipformer KWS 3.3M, fp32)",
    "sherpa-onnx kws-models 发布页（k2-fsa/sherpa-onnx），WenetSpeech 训练的 Zipformer 关键词模型": "sherpa-onnx kws-models release page (k2-fsa/sherpa-onnx), Zipformer keyword model trained on WenetSpeech",
    "store_total_events - state_change 噪声（事件页可读的业务事件）": "store_total_events - state_change noise (business events readable on the events page)",
    "total_events - noise_events，即事件页可展示的业务事件": "total_events - noise_events, i.e. business events shown on the events page",
    "世界与治理": "World & governance",
    "信任内核": "Trust core",
    "全库存储的审计事件（与 历史记录 同源）": "Audit events stored in the full database (same source as History)",
    "全库存储的审计事件（与 历史记录 的 audit_store.total_events 同源）": "Audit events stored in the full database (same source as History’s audit_store.total_events)",
    "内存近期缓冲；进程重启即丢。持久历史见 历史记录": "Recent in-memory buffer; lost on restart. For durable history, see History",
    "内核内部 state_change 事件（不进事件页、不进驾驶舱动态）": "Internal kernel state_change events (not shown on the events page or in cockpit activity)",
    "内核闭环": "Kernel loop",
    "同一 Wi-Fi 下的其他设备可能嗅探到本页面的流量（当前是明文 HTTP）。仅在可信任的家庭网络开启；不要在咖啡馆、酒店、公司访客网络打开。": "Other devices on the same Wi-Fi could sniff this page’s traffic (currently plain HTTP). Only enable on a trusted home network; never on café, hotel, or office guest networks.",
    "备份与数据在同一磁盘": "Backups share the same disk as the data",
    "备份与数据在同一磁盘，磁盘损坏时无法恢复。当前未配置 JARVIS_UPGRADE_BACKUP_ROOT（未启用跨盘备份）；如需跨盘备份，请把它指向另一块磁盘。": "Backups share the same disk as the data — a disk failure loses both. JARVIS_UPGRADE_BACKUP_ROOT is not set (cross-disk backup disabled); to enable it, point it at another disk.",
    "尚未执行升级操作": "No upgrade has been run yet",
    "已允许": "Allowed",
    "开启后只会把检索词发到 hn.algolia.com、api.github.com、export.arxiv.org 这几个公开站点（无需登录）。只发送提炼后的关键词；不发送你的对话内容、对话历史、个人画像、账号信息或 API Key。": "When on, only search terms go to these public sites (hn.algolia.com, api.github.com, export.arxiv.org — no sign-in needed). Only refined keywords are sent; never your chat content, chat history, profile, account info, or API keys.",
    "当前账号子树可读的审计事件": "Audit events readable under the current account subtree",
    "当前账号子树可读的审计事件（本页列表上限内展示）": "Audit events readable under the current account subtree (shown within this page’s list limit)",
    "执行内核": "Execution core",
    "未定价模型只统计用量、不参与预算拦截：成本未知，既不会被当成 0 元放行，也不会因为缺少价格而被拒绝。": "Unpriced models only count usage and never trigger budget blocks: with unknown cost, they are neither passed as $0 nor rejected for missing a price.",
    "本地唤醒还没接通：KWS 唤醒模型还没下（约 32MB，sherpa-onnx kws-models 发布页，Apache-2.0）。点“下载唤醒模型”，下完验大小与 SHA-256 再用，之后离线。": "Local wake-up isn’t connected yet: the KWS wake-word model hasn’t been downloaded (about 32 MB, sherpa-onnx kws-models release page, Apache-2.0). Tap “Download wake-word model”; after it downloads, verify size and SHA-256, then it works offline.",
    "模拟服务（内置）": "Mock service (built-in)",
    "治理内核": "Governance core",
    "点“下载唤醒模型”（约 32MB，联网一次）。": "Tap “Download wake-word model” (about 32 MB, one online download).",
    "登录成功": "Sign-in succeeded",
    "组织与任务": "Organization & tasks",
    "认知内核": "Cognition core",
    "访问凭据与密钥保存在本机 Vault（凭据库）中，不上传、不明文存放。模型密钥在模型管理中填写与更换。列表只显示掩码值；完整凭据只在你点「查看完整」时显示一次。": "Access credentials and keys are stored in this machine’s Vault (credential store) — never uploaded, never in plain text. Model keys are filled in and rotated in model management. The list shows masked values only; full credentials appear once, only when you tap “View full”.",
    "远程模式打开后，手机在外面也能连到这台电脑上的 Jarvis。登录、审批与审计不变，但请只在可信任的 Tailscale 账号下使用；不用时请关掉，恢复成“只本机能用”。注意：电脑关机、断电或断网时，手机照样连不上。": "With remote mode on, your phone can reach Jarvis on this computer from outside. Sign-in, approvals, and audit stay the same — but use it only under a trusted Tailscale account, and turn it off when not in use to go back to “this machine only”. Note: if the computer is off, loses power, or goes offline, your phone can’t connect either.",
    "静音满这么久算说完，自动停录送转写；400/600/800/1200 四档，按真机实测（切早/切晚次数）选，默认 800ms。": "Silence this long counts as finished speaking — recording stops and is sent for transcription; four settings (400/600/800/1200), pick by real-device testing (early/late cut counts), default 800ms.",
    "验证与进化": "Verification & evolution",
    "中文": "Chinese",
    "界面语言：中文或英文。英文模式由语言叠加层翻译（品牌名只留 Jarvis）。": "Interface language: Chinese or English. In English mode the language overlay translates the UI (only the brand name “Jarvis” stays).",
    "语言切换未成功，请稍后重试": "Couldn't switch language — please try again later",
    "选择语言": "Choose language",
    "语音唤醒": "Voice wake-up",
    "语音对话": "Voice chat",
    "说明": "Notes",
    "请确认是否继续。": "Please confirm to continue.",
    "读取离席锁设置未成功": "Couldn't read idle-lock settings",
    "费用": "Cost",
    "贾维斯": "Jarvis",
    "贾维斯工作台": "Jarvis workbench",
    "运行概况": "Operations",
    "运行编号": "Run ID",
    "还没有常驻规则。": "No standing rules yet.",
    "还没有消息": "No messages yet",
    "这个 Bot 是干什么的（必填）": "What does this Bot do? (required)",
    "这个 Bot 没有例行程序。": "This Bot has no routines.",
    "这个 Bot 还没有记忆。第一句话里交代的任务会写在这里。": "This Bot has no memory yet. Tasks from your first message will be written here.",
    "这张卡不在你账上，不能由你决定。": "This card isn't on your account — you can't decide it.",
    "这里是本机的登录状态：凭据未配置就无法登录，账号数以这里为准。": "This is the sign-in status on this machine: without configured credentials, sign-in is unavailable; the account count shown here is authoritative.",
    "这里还没有内容。": "Nothing here yet.",
    "进度": "Progress",
    "连接中心": "Connection center",
    "选择 Agent": "Choose Agent",
    "通知中心": "Notifications",
    "通知已读": "Notifications read",
    "锁定未成功，请稍后重试": "Couldn't lock — please try again later",
    "闲置超时": "Idle timeout",
    "闸门待批": "Gate pending",
    "阶段门禁": "Stage gate",
    "附件：": "Attachment: ",
    "降级": "Degraded",
    "需要你确认": "Needs your confirmation",
    "青": "Teal",
    "页面不存在": "Page not found",
    "验证交付": "Verification",
    "黄": "Yellow",
    "黑": "Black",
    "默认模型": "Default model",
    "（上一条回复中断，未完成——原消息已放回输入框，点发送可重发。）": "(The previous reply was interrupted — the original message is back in the input; send again to retry.)"
,
    "大": "Large",
    "特大": "Extra large",
    "24 小时内有消息（本地按最近消息推断，非后端在线状态）": "Active in the last 24h (inferred from recent messages locally, not a live backend status)",
    "@点名选择 Bot": "@mention to pick a bot",
    "Bot 备注": "Bot notes",
    "Bot 备注（仅本机保存）": "Bot notes (saved on this device only)",
    "Bot 接力": "Bot handoff",
    "Bot 状态灯": "Bot status light",
    "Bot 级权限未接后端，按成员页权限为准。": "Bot-level permissions aren't connected to the backend yet; the members page permissions apply.",
    "■ 停止": "■ Stop",
    "」的对话摘要，请继续处理：\n": "” summary — please continue: \n",
    "」（摘要": "” (summary ",
    "【接力】来自 Bot「": "[Handoff] from bot “",
    "不使用模板": "Don't use a template",
    "个": " items",
    "为什么交接（可选）": "Why hand over (optional)",
    "交接": "Hand over",
    "交接 Bot": "Hand over bot",
    "交接「": "Hand over “",
    "交接中…": "Handing over…",
    "交接给其他 Bot…": "Hand over to another bot…",
    "交给": "To",
    "从模板新建": "New from template",
    "会议模式": "Meeting mode",
    "会议模式已开：免打扰，通知暂不推送（仅本机）": "Meeting mode on: do not disturb, notifications paused (this device only)",
    "会议模式：开": "Meeting mode: on",
    "位置": "Position",
    "保存标注": "Save annotations",
    "全屏": "Full screen",
    "关闭标签": "Close tab",
    "分组：": "Group: ",
    "删除": "Delete",
    "发送摘要接力": "Send summary handoff",
    "取消引用": "Cancel quote",
    "取消置顶对话": "Unpin conversation",
    "合并 Bot": "Merge bots",
    "合并「": "Merge “",
    "合并中…": "Merging…",
    "合并到": "Merge into",
    "合并到其他 Bot…": "Merge into another bot…",
    "合并新建失败": "Failed to create merged bot",
    "后端暂无聊天已读回执端点（仅收件箱有 /v1/inbox/messages/{id}/read），已读状态未接入": "The backend has no chat read-receipt endpoint yet (only /v1/inbox/messages/{id}/read in the inbox); read status is not connected",
    "图片标注": "Image annotations",
    "字）。": " characters).",
    "存为模板": "Save as template",
    "展开侧栏": "Expand sidebar",
    "已接力给「": "Handed over to “",
    "已离线：网络断开，消息会暂存，恢复后自动重连。": "Offline: network disconnected, messages will be queued and auto-reconnect when back.",
    "已读：未接入": "Read: not connected",
    "归档": "Archive",
    "录音启动失败": "Failed to start recording",
    "录音需要麦克风权限（浏览器已拒绝或本机无麦克风）。": "Recording needs microphone permission (the browser denied it or this device has no microphone).",
    "恢复": "Restore",
    "打开的 Bot": "Open bot",
    "打开这个 Bot 且没有历史消息时，先显示这句欢迎语（只保存在本机）…": "When this bot is opened with no history, show this welcome line first (saved on this device only)…",
    "把当前对话摘要交给：": "Hand the current conversation summary to: ",
    "把这个 Bot 的待办交接给另一个 Bot（POST /v1/a2b/delegate）。": "Hand this bot's pending items to another bot (POST /v1/a2b/delegate).",
    "折叠侧栏": "Collapse sidebar",
    "折叠成图标": "Collapse to icons",
    "接力中…": "Handing off…",
    "接力把最近 10 条对话摘要发给目标 Bot（走 /v1/chat/stream），不迁移历史。": "Handoff sends a summary of the last 10 messages to the target bot (via /v1/chat/stream) without moving history.",
    "接力未成功": "Handoff failed",
    "接力未成功（": "Handoff failed (",
    "接力目标 Bot": "Handoff target bot",
    "接力给其他 Bot…": "Hand off to another bot…",
    "搜本对话": "Search this chat",
    "搜本对话（仅已加载的记录）…": "Search this chat (loaded messages only)…",
    "新建一个合并后的 Bot（名字、角色、简介拼接），并把原来的两个 Bot 归档（可在侧栏“已归档”里恢复）。": "Create a merged bot (name, role and intro combined) and archive the two original bots (restorable under “Archived” in the sidebar).",
    "无消息记录，状态未知（本地按最近消息推断，非后端在线状态）": "No message history, status unknown (inferred from recent messages locally, not a live backend status)",
    "无角色": "No role",
    "最近使用": "Recently used",
    "最近消息：": "Latest message: ",
    "未接入：后端暂无消息撤回端点": "Not connected: the backend has no message-recall endpoint yet",
    "本对话内": "In this chat: ",
    "条": " entries",
    "标准模式": "Standard mode",
    "标注图片": "Annotate image",
    "标注图片：": "Annotate image: ",
    "标注文字": "Annotation text",
    "次）…": " times)…",
    "欢迎语": "Welcome line",
    "欢迎语只在本机显示，不发给模型。": "The welcome line only shows on this device; it is never sent to the model.",
    "欢迎语（仅本机）": "Welcome line (this device only)",
    "正在录音，点按停止": "Recording — tap to stop",
    "没有匹配的 Bot": "No matching bot",
    "没有录到声音，请重试。": "No audio captured, please try again.",
    "没有识别出文字（可能录音太短或太安静）。": "No speech recognized (the recording may be too short or too quiet).",
    "添加标注": "Add annotation",
    "点图片放一个标注点，再写一句话；标注点位只保存在本机，标注文字随消息发出。": "Tap the image to drop an annotation point, then write a line; points are saved on this device only, the text goes out with the message.",
    "点按开始录音": "Tap to start recording",
    "画像": "Profile",
    "确认交接": "Confirm handoff",
    "确认合并": "Confirm merge",
    "给这个 Bot 写一句备注，只保存在本机浏览器里…": "Write a note for this bot, saved in this browser only…",
    "网络中断，正在重连（第": "Network interrupted, reconnecting (attempt ",
    "置顶对话": "Pin conversation",
    "识别中…": "Recognizing…",
    "语音识别未成功": "Speech recognition failed",
    "超过 24 小时无消息（本地按最近消息推断，非后端在线状态）": "No messages for over 24h (inferred from recent messages locally, not a live backend status)",
    "这处要标什么？例如：这里改红色": "What to mark here? e.g. change this to red",
    "迷你模式": "Mini mode",
    "退出全屏": "Exit full screen",
    "选择 Bot": "Select a bot",
    "选择目标 Bot…": "Select a target bot…",
    "面包屑": "Breadcrumbs",
    "默认对话": "Default conversation",
    "交出方": "From",
    "例如：我出差三天，B 接手": "e.g. I’m away for three days, B takes over",
    "例如：金额超预算，等下周再批": "e.g. amount is over budget, approve next week",
    "先勾选要批量处理的项。": "Select items to batch-process first.",
    "全部": "All",
    "原因（拒绝必填，也会随批准一并记录）": "Reason (required for rejection, also recorded with approvals)",
    "原因：": "Reason: ",
    "发起方 Bot（可空）": "Requesting bot (optional)",
    "委托…": "Delegating…",
    "委托原因": "Delegation reason",
    "委托未成功，请稍后重试": "Delegation failed, please try again later",
    "委托要写原因。": "Delegation needs a reason.",
    "委托要选接手的 Bot。": "Delegation needs a bot to take over.",
    "委托这项审批": "Delegate this approval",
    "审批历史": "Approval history",
    "审批历史状态": "Approval history status",
    "审批委托": "Approval delegation",
    "已决与过期的审批都在这里；原因随决定一并记录。": "Decided and expired approvals live here; reasons are recorded with each decision.",
    "批量批准（仅这一次）": "Batch approve (this once only)",
    "批量拒绝（每项原因必填）": "Batch reject (a reason is required for each item)",
    "批量选中": "Batch selected",
    "批量：已选": "Batch: selected ",
    "拒绝要写原因（必填）。": "Rejection needs a reason (required).",
    "确认委托": "Confirm delegation",
    "这个状态下没有审批记录。": "No approval records in this state.",
    "选择接手的 Bot…": "Select a bot to take over…",
    "高风险": "High risk",
    "以下三项只保存在本机浏览器，换设备即恢复默认；改完立即生效（字号/夜间变暗作用于全站）。": "These three settings are saved in this browser only and reset on another device; changes take effect immediately (font size and night dim apply site-wide).",
    "启用夜间模式定时": "Enable night-mode schedule",
    "夜间开始": "Night starts",
    "夜间模式定时": "Night-mode schedule",
    "夜间模式定时已关。": "Night-mode schedule is off.",
    "夜间模式定时已开（到点自动变暗）。": "Night-mode schedule is on (dims automatically at the set time).",
    "夜间模式是定时变暗（亮度滤镜），不是第二套深色主题——P1-1 单浅色主题不变。": "Night mode is a scheduled dimming (brightness filter), not a second dark theme — the P1-1 single light theme stays.",
    "夜间结束": "Night ends",
    "字体大小": "Font size",
    "字体已改：": "Font size changed: ",
    "开始": "Start",
    "打码只作用于显示层：API Key（sk-…）、手机号、银行卡号在聊天记录里显示为掩码，原始消息文本与发送内容不动。": "Masking only affects the display layer: API keys (sk-…), phone numbers and card numbers show masked in chat; the original message text and what is sent stay unchanged.",
    "敏感信息打码": "Mask sensitive info",
    "敏感信息打码已关。": "Sensitive-info masking is off.",
    "敏感信息打码已开：聊天里显示的 Key/手机号/卡号会被打码（仅显示层，原文不动）。": "Sensitive-info masking is on: keys, phone numbers and card numbers in chat are masked (display layer only, original text unchanged).",
    "显示与护眼（仅本机）": "Display & eye care (this device only)",
    "标准": "Standard",
    "结束": "End",
    "个会话。": " sessions.",
    "会话 ID（留空导出全部会话）": "Session ID (leave empty to export all sessions)",
    "如 workbench-<bot_id>": "e.g. workbench-<bot_id>",
    "导出中…": "Exporting…",
    "导出会话 ID": "Export session ID",
    "导出全部数据为 ZIP，或导出聊天记录为 JSON。旧 Actions 里的「导出我的数据」曾标为 GET，实际后端是 POST，这里已按 POST 接线。": "Export all data as ZIP, or chat history as JSON. The old Actions entry labeled “Export my data” as GET, but the backend is actually POST — wired as POST here.",
    "导出我的全部数据（ZIP）": "Export all my data (ZIP)",
    "导出未成功（": "Export failed (",
    "导出聊天记录": "Export chat history",
    "已导出全部数据（ZIP 已下载）。": "All data exported (ZIP downloaded).",
    "已导出聊天记录：": "Exported chat history: ",
    "数据导出（392）": "Data export (392)",
    /* ---- E5 子批 1（401–425） ---- */
    "Bot 新名字": "New Bot name",
    "★ 已收藏": "★ Favorited",
    "侧栏排序": "Sidebar sort",
    "侧栏颜色": "Sidebar color",
    "先写分组名字。": "Name the group first.",
    "全部折叠": "Collapse all",
    "冰川蓝": "Glacier blue",
    "分组名字不能为空。": "Group name cannot be empty.",
    "分组新名字": "New group name",
    "分组颜色": "Group color",
    "分组颜色（仅本机）": "Group color (this device only)",
    "创建": "Create",
    "双击改名": "Double-click to rename",
    "取消置底": "Unpin from bottom",
    "只看收藏": "Favorites only",
    "定位": "Locate",
    "定位当前 Bot": "Locate current Bot",
    "已隐藏（仅本机）": "Hidden (this device only)",
    "底": "Bottom",
    "折叠全部分组": "Collapse all groups",
    "拖动调整侧栏宽度": "Drag to resize sidebar",
    "拖动调整侧栏宽度（仅本机记忆）": "Drag to resize sidebar (remembered on this device only)",
    "暖白": "Warm white",
    "有新消息（本机按上次打开时间计，未读数未接后端）": "New messages (counted locally from last open; unread count is not connected to the backend)",
    "有未确认通知": "Unacknowledged notifications",
    "未接入：后端暂无消息删除端点": "Not connected: no message-delete endpoint on the backend",
    "未接入：后端暂无消息编辑端点": "Not connected: no message-edit endpoint on the backend",
    "看全部消息": "Show all messages",
    "离线": "Offline",
    "置底": "Pin to bottom",
    "置底到侧栏底部": "Pin to sidebar bottom",
    "取消置底（仅本机）": "Unpin from bottom (this device only)",
    "置底到侧栏底部（仅本机）": "Pin to sidebar bottom (this device only)",
    "收藏仅保存在本机": "Favorites are saved on this device only",
    "置顶优先": "Pinned first",
    "藏": "Hide",
    "隐藏此 Bot（仅本机）": "Hide this Bot (this device only)",
    "隐藏（仅本机）": "Hide (this device only)",
    "默认": "Default",
    "头像换图": "Change avatar image",
    "传一张自己的图片做头像（PNG/JPG/GIF/WebP，2MB 以内）；删了图就回到颜色+形状头像。": "Upload your own picture as the avatar (PNG/JPG/GIF/WebP, under 2MB); delete it to go back to the color + shape avatar.",
    "选择头像图片": "Choose avatar image",
    "删头像图，回到颜色+形状": "Delete avatar image, back to color + shape",
    "头像已换。": "Avatar changed.",
    "头像图已删，回到颜色+形状头像。": "Avatar image deleted; back to the color + shape avatar.",
    "头像上传未成功，请稍后再试。": "Avatar upload failed. Please try again later.",
    "删除未成功，请稍后再试。": "Delete failed. Please try again later.",
  };
  window.JARVIS_I18N_DICT = DICT;
  /* reverse map so the overlays can still find the shell's real
     (Chinese) nav targets / capsules after translation */
  var REV = {};
  Object.keys(DICT).forEach(function (k) { if (!(DICT[k] in REV)) REV[DICT[k]] = k; });
  window.JARVIS_I18N_REV = REV;

  /* anchored patterns for counted / composite strings */
  var PATTERNS = [
    [/^(\d+) 小时$/, function (m) { return m[1] + (m[1] === "1" ? " hour" : " hours"); }],
    [/^日常 · (\d+)$/, function (m) { return "Daily · " + m[1]; }],
    [/^全部 · (\d+)$/, function (m) { return "All · " + m[1]; }],
    [/^更多 · 还有 (\d+) 个入口$/, function (m) { return "More · " + m[1] + " more entries"; }],
    [/^通知，(\d+) 条$/, function (m) { return "Notifications, " + m[1] + " unread"; }],
    [/^已进入「(.+)」$/, function (m) { return "Entered “" + (DICT[m[1]] || m[1]) + "”"; }],
    [/^打开工作区总览：(.+)$/, function (m) { return "Open workspace overview: " + m[1]; }],
    [/^已新建分组「(.+)」$/, function (m) { return "Created group “" + m[1] + "”"; }],
    [/^已新建分组「(.+)」（已存后端）$/, function (m) { return "Created group “" + m[1] + "” (saved)"; }],
    /* R5 Fix-C: overlay toast 串（B-01 #18 / B-12）。旧版「还没加载出来」
       两串在 R4 Fix-A 后已不在代码路径，仍留模式作兜底；「没有对应的页面」
       为 Fix-A 后唯一无映射导航提示。 */
    [/^入口「(.+)」没有对应的页面$/, function (m) { return "No page for the “" + (DICT[m[1]] || m[1]) + "” entry"; }],
    [/^入口「(.+)」还没加载出来，请稍后再点一次$/, function (m) { return "The “" + (DICT[m[1]] || m[1]) + "” entry hasn't loaded yet — try again in a moment."; }],
    [/^退出按钮还没加载出来，请稍后再点一次$/, function () { return "The sign-out button hasn't loaded yet — try again in a moment."; }],
    [/^已把「(.+)」填进输入框，发送即可$/, function (m) { return "“" + m[1] + "” is filled in — just send it"; }],
    [/^已回工作台，「(.+)」会填进输入框$/, function (m) { return "Back at the workbench — “" + m[1] + "” will be filled in"; }],
    [/^语音识别：「(.+)」已填入输入框$/, function (m) { return "Voice input: “" + m[1] + "” filled in"; }],
    /* E12 (Wave 3): core-page composite strings (templates / JSX-split). */
    /* E12: backend-rendered composites (audit rows, voice counts). */
    [/^登录：(.+)（登录成功）$/, function (m) { return "Sign-in: " + m[1] + " (succeeded)"; }],
    [/^账号 · 注册：(.+)（已允许）$/, function (m) { return "Account · Registered: " + m[1] + " (allowed)"; }],
    [/^(\d+) 句 16kHz 合成语音（Matcha 中文单音色 × (\d+) 句 × 语速 ([\d./]+)）$/, function (m) { return m[1] + " synthetic voice clips at 16kHz (Matcha Chinese single voice × " + m[2] + " clips × speeds " + m[3] + ")"; }],
    [/^(\d+) 条（(\d+) 条真人声：声纹固件 (\d+) 条 \+ 模型自带测试录音 (\d+) 条；(\d+) 条合成无关句）$/, function (m) { return m[1] + " clips (" + m[2] + " real voices: " + m[3] + " voiceprint firmware + " + m[4] + " built-in model test recordings; " + m[5] + " synthetic unrelated sentences)"; }],
    [/^请求未成功（(.+?)），请稍后重试$/, function (m) { return "Request failed (" + m[1] + "), please try again later"; }],
    [/^上传未成功（(.+?)），请稍后重试$/, function (m) { return "Upload failed (" + m[1] + "), please try again later"; }],
    [/^已导出 (\d+) 条记忆。$/, function (m) { return "Exported " + m[1] + " memories."; }],
    /* E14: export-manifest blocks (dynamic timestamps / counts). */
    [/^# 我的任务\n\n- 导出时间（UTC）：(.+)\n- 任务数：(\d+)$/, function (m) { return "# My tasks\n\n- Exported at (UTC): " + m[1] + "\n- Tasks: " + m[2]; }],
    [/^# 我的文件清单\n\n- 导出时间（UTC）：(.+)\n- 文件数：(\d+)\n\n只含路径与大小，不含文件内容；疑似凭据的文件不在清单里。$/, function (m) { return "# My file manifest\n\n- Exported at (UTC): " + m[1] + "\n- Files: " + m[2] + "\n\nPaths and sizes only, no file contents; files that look like credentials are excluded."; }],
    [/^# 我的记忆（(.+)）\n\n- 导出时间（UTC）：(.+)\n- 条数：(\d+)$/, function (m) { return "# My memories (" + m[1] + ")\n\n- Exported at (UTC): " + m[2] + "\n- Entries: " + m[3]; }],
    [/^· 正在回复（已等 (\d+) 秒）$/, function (m) { return "· Replying (waited " + m[1] + "s)"; }],
    [/^已打开(.+)。$/, function (m) { return "Opened " + (DICT[m[1]] || m[1]) + "."; }],
    [/^每 (\d+) 秒无操作即锁定$/, function (m) { return "Locks after " + m[1] + "s idle"; }],
    [/^（默认：(.+)）$/, function (m) { return "(Default: " + m[1] + ")"; }],
    [/^剩余 (\d+) 秒$/, function (m) { return m[1] + "s left"; }],
    [/^剩余约 (\d+) 分钟$/, function (m) { return "About " + m[1] + " min left"; }],
    [/^· 目标：(.+)$/, function (m) { return "· Targets: " + m[1]; }],
    [/^· 由 (.+) 创建$/, function (m) { return "· Created by " + m[1]; }],
    [/^· 运行 (\S+)$/, function (m) { return "· Run " + m[1]; }],
    [/^运行：(.+)（(.+)）$/, function (m) { return "Run: " + m[1] + " (" + m[2] + ")"; }],
    [/^命中常驻规则：(.+)$/, function (m) { return "Matched standing rule: " + m[1]; }],
    [/^已按常驻规则处理：批准 (\d+) 项，匹配 (\d+) 项，跳过 (\d+) 项。$/, function (m) { return "Processed by standing rule: approved " + m[1] + ", matched " + m[2] + ", skipped " + m[3] + "."; }],
    [/^上传未成功（(.+)$/, function (m) { return "Upload failed (" + m[1].replace(/）$/, ")"); }],
    [/^请求未成功（(.+)$/, function (m) { return "Request failed (" + m[1].replace(/）$/, ")"); }],
    [/^检查结果：(.+)$/, function (m) { return "Check result: " + m[1]; }],
    [/^运行 (\S+) · ?(.*)$/, function (m) { return "Run " + m[1] + " · " + (DICT[m[2]] || m[2]); }],
    [/^(.+)：请先填“(.+)。$/, function (m) { return (DICT[m[1]] || m[1]) + ": please fill in “" + (DICT[m[2]] || m[2]) + "” first."; }],
    [/^按可撤性：(.+)$/, function (m) { return "By reversibility: " + m[1]; }],
    [/^按类型：(.+)$/, function (m) { return "By type: " + m[1]; }],
    [/^(我|贾维斯)：(.+)$/, function (m) { return (m[1] === "我" ? "Me" : "Jarvis") + ": " + m[2]; }],
    [/^Bot 交接：(.+) → (.+)$/, function (m) { return "Bot handoff: " + m[1] + " → " + m[2]; }],
    [/^\n（图片标注：(.+)）$/, function (m) { return "\n(Image annotations: " + m[1] + ")"; }],
    [/^合并自 (.+) 与 (.+)。$/, function (m) { return "Merged from " + m[1] + " and " + m[2] + "."; }],
    [/^已交接给「(.+)」(?:（记录 (.+)）)?。$/, function (m) { return "Handed over to “" + m[1] + "”" + (m[2] ? " (record " + m[2] + ")." : "."); }],
    [/^已合并为「(.+)」，原两个 Bot 已归档（可在侧栏“已归档”里恢复）。$/, function (m) { return "Merged into “" + m[1] + "”; the two original bots are archived (restorable under “Archived” in the sidebar)."; }],
    [/^语音识别未成功（(.+)）$/, function (m) { return "Speech recognition failed (" + m[1] + ")"; }],
    [/^决定于 (.+)$/, function (m) { return "Decided on " + m[1]; }],
    [/^已委托给 (.+)。(.*)$/, function (m) { return "Delegated to " + m[1] + "." + (m[2] ? " " + m[2] : ""); }],
    [/^批量处理完成：成功 (\d+) 项(?:，失败 (\d+) 项)?。$/, function (m) { return "Batch done: " + m[1] + " succeeded" + (m[2] ? ", " + m[2] + " failed" : "") + "."; }],
    [/^批量拒绝要给每项写原因：还有 (\d+) 项没写。$/, function (m) { return "Batch rejection needs a reason for each item: " + m[1] + " still missing."; }],
    [/^由 (.+)$/, function (m) { return "By " + m[1]; }],
  ];

  function resolveLang() {
    try {
      var saved = localStorage.getItem(LANG_KEY);
      if (saved === "en" || saved === "zh") return saved;
    } catch (e) {}
    /* Wave 2 P1-6：默认中文（不再跟浏览器语言走英文）。 */
    return "zh";
  }
  var LANG = resolveLang();
  window.JARVIS_LANG = LANG;
  try { document.documentElement.setAttribute("lang", LANG === "en" ? "en" : "zh-CN"); } catch (e) {}
  /* E12: programmatic switch for the Settings page (same key + reload,
     same behaviour as the floating switch). */
  window.__jarvisSetLang = function (lang) {
    if (lang !== "en" && lang !== "zh") return false;
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) { return false; }
    location.reload();
    return true;
  };


  /* React splits some shell strings into several text nodes around
     interpolated values (counts, parenthesised clauses), so those
     strings never appear whole in a single node. FRAGMENTS maps the
     individual node pieces; the composed result reads naturally. */
  var FRAGMENTS = {
    "日常 ·": "Daily ·",
    "全部 ·": "All ·",
    "更多 · 还有": "More ·",
    "个入口": "more entries",
    "已进入「": "Entered “",
    "」": "”",
    "这台电脑不是 Windows，电脑操控不可用（": "This computer isn't Windows — computer control is unavailable (",
    "电脑操控只能在 Windows 上用": "computer control is Windows-only",
    "）。": ").",
    /* E12: JSX-split node pieces on core pages. */
    "剩余": "Remaining",
    "秒": "s",
    "分钟": "min",
    "剩余约": "About",
    "。没有配 Key 时回复会比较慢，": ". Without a Key, replies are slower, ",
    "内存 —": "Memory —",
    "磁盘 —": "Disk —",
    "网关 —": "Gateway —",
    /* E12: JSX-split node pieces, round 2 (Workbench/Approvals/Settings/HealthBar/ui). */
    "。锁屏后需重新输入密码才能继续。": ". You’ll need to re-enter your password to continue after locking.",
    "保留": "Keep",
    "共": "Total ",
    "内存": "Memory",
    "删除 Bot「": "Delete Bot “",
    "可撤性：": "Reversibility: ",
    "审批": "Approvals",
    "密钥存储：": "Key storage: ",
    "当前日志": "Current log",
    "待发送附件：": "Attachment to send: ",
    "按状态：": "By status: ",
    "有": "There are ",
    "来源：": "Source: ",
    "正在等模型回复…已等": "Waiting for the model… waited ",
    "磁盘": "Disk",
    "离开多久后自动锁屏：": "Lock automatically after being away for: ",
    "网关": "Gateway",
    "项": " items",
    "项待审批，点右上角“审批”查看处理，任务状态在聊天中提示。": " items pending approval. Tap “Approvals” at the top right; task status is shown in chat.",
    "项（展开请看详情）。": " items (expand for details).",
    "次": " times",
    /* E14: decision hits fragment (Memory page). */
    "· 命中": "· Hits ",
    /* E12: backend-rendered count fragments. */
    "个模型": " models",
    "天，上限": " days, cap ",
    "（Key 不在此显示明文）": "(Keys are never shown in plain text here)",
  };

  function translateText(core) {
    if (!core) return null;
    if (Object.prototype.hasOwnProperty.call(DICT, core)) return DICT[core];
    if (Object.prototype.hasOwnProperty.call(FRAGMENTS, core)) return FRAGMENTS[core];
    for (var i = 0; i < PATTERNS.length; i++) {
      var m = PATTERNS[i][0].exec(core);
      if (m) return PATTERNS[i][1](m);
    }
    return null;
  }
  function translateLoose(value) {
    if (!value) return value;
    var trimmed = value.trim();
    var out = translateText(trimmed);
    if (out === null) return value;
    return value.replace(trimmed, out);
  }

  /* ================= language switch ================= */
  var styleDone = false;
  function ensureStyle() {
    if (styleDone) return; styleDone = true;
    var st = document.createElement("style");
    st.textContent =
      ".ji18n-switch{font:inherit;font-size:12px;line-height:1;padding:6px 10px;" +
      "border-radius:999px;border:1px solid rgba(140,160,190,.45);background:transparent;" +
      "color:inherit;cursor:pointer;white-space:nowrap}" +
      ".ji18n-switch:hover{border-color:rgba(140,160,190,.9)}" +
      ".ji18n-switch-login{position:fixed;top:14px;right:16px;z-index:30;" +
      "background:rgba(20,26,38,.85);color:#e8eef7}" +
      /* R5 Fix-C (B-17 ①): 未来主题工作台右栏 324px 玻璃面板顶栏
         （数据 / 我的空间页签）会被右上角 fixed 开关盖住右缘；桌面
         宽度下把开关左移到面板左侧，登录页与子页面（无 .wb-shell）
         保持右上角不动。
         Wave 2 (P1-10)：浮动开关 z-index 由 9999 降为 30——它在登录/
         首启时创建后一直留在右上角（R1 G6），工作台上会盖住抽屉
         （z-60）、弹窗（z-50）、移动端详情（z-40）的关闭按钮，
         实测盖住审批抽屉 × 致其无法点关；30 仍高于页面常规内容，
         登录页无上述浮层故可见性不受影响。 */
      "@media (min-width:1100px){body.jf-on:has(.wb-shell) .ji18n-switch-login{right:340px}}";
    document.head.appendChild(st);
  }
  function ensureSwitch() {
    if (document.getElementById("ji18n-switch")) return;
    ensureStyle();
    var btn = document.createElement("button");
    btn.type = "button"; btn.id = "ji18n-switch"; btn.className = "ji18n-switch";
    btn.textContent = LANG === "en" ? "中文" : "EN";
    btn.setAttribute("aria-label", LANG === "en" ? "Switch to Chinese" : "切换到英文 / Switch to English");
    btn.addEventListener("click", function () {
      try { localStorage.setItem(LANG_KEY, LANG === "en" ? "zh" : "en"); } catch (e) {}
      location.reload();
    });
    var host = document.querySelector(".os-topbar-actions") || document.querySelector(".os-topbar");
    if (host) { host.appendChild(btn); return; }
    if (document.querySelector(".os-login")) {
      btn.classList.add("ji18n-switch-login");
      document.body.appendChild(btn);
      return;
    }
    /* R1 G6: never leave the page without a switch just because the
       shell has not rendered its landmarks yet — float it (login
       style) as soon as a body exists; the interval in boot() keeps
       re-offering it, and once a topbar appears the button stays
       where it landed (one button only, by id). */
    if (document.body) {
      btn.classList.add("ji18n-switch-login");
      document.body.appendChild(btn);
    }
  }

  /* ================= translation engine (en mode only) ============ */
  var applying = false;
  function applyI18n() {
    if (LANG !== "en" || !document.body || applying) return;
    applying = true;
    try {
      var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
        acceptNode: function (node) {
          if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
          var p = node.parentElement;
          if (!p) return NodeFilter.FILTER_REJECT;
          if (p.closest("script, style, textarea, .ji18n-skip")) return NodeFilter.FILTER_REJECT;
          if (p.id === "ji18n-switch") return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      });
      var nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach(function (node) {
        var v = node.nodeValue;
        var out = translateLoose(v);
        if (out !== v) node.nodeValue = out;
      });
      document.querySelectorAll("[placeholder], [aria-label], [title]").forEach(function (el) {
        if (el.id === "ji18n-switch") return;
        ["placeholder", "aria-label", "title"].forEach(function (attr) {
          var v = el.getAttribute(attr);
          if (!v) return;
          var out = translateLoose(v);
          if (out !== v) el.setAttribute(attr, out);
        });
      });
    } catch (e) { /* translation must never break the shell */ }
    applying = false;
  }

  var pending = false;
  var obs = null;
  function schedule() {
    ensureSwitch();
    if (LANG !== "en") return;
    if (pending) return; pending = true;
    setTimeout(function () { pending = false; applyI18n(); }, 150);
  }
  function boot() {
    ensureSwitch();
    applyI18n();
    if (document.body && window.MutationObserver && !obs) {
      obs = new MutationObserver(schedule);
      obs.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["placeholder", "aria-label", "title"] });
    }
    /* belt-and-braces: surfaces the shell re-renders on its own polls
       can outrun the mutation debounce; a slow periodic re-apply keeps
       English steady-state complete (text-node walk only, cheap). */
    if (LANG === "en") setInterval(applyI18n, 2500);
    /* the login shell and topbar render asynchronously; keep offering
       the switch until it lands (bounded, like the future overlay) */
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      ensureSwitch(); applyI18n();
      if (document.getElementById("ji18n-switch") || tries > 40) clearInterval(iv);
    }, 400);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
