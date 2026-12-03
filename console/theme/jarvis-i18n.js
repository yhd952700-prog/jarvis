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
     jarvis.theme.mode.v1). Default follows the browser language:
     en-* -> English, anything else -> Chinese (the shell's native
     language). The switch button flips the stored value and reloads,
     exactly like the future/classic theme switch, so switching back
     to Chinese restores the shell's original copy untouched.
   - In English mode a MutationObserver re-applies translation after
     every DOM change, so dynamically rendered surfaces (approval
     cards, chat rows, toasts) are followed. Matching is exact
     whole-text against the dictionary (plus a few anchored patterns
     for counted strings), anchored to leaf text nodes — user content
     (chat messages the owner typed, Bot names, group names) is never
     a dictionary key and is left alone.
   - Brand / proper nouns （贾维斯， 鎏灏環球） are kept as-is and are
     NOT dictionary keys.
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
    "「我的空间」还没加载出来，请稍后再点一次": "“My Space” hasn't loaded yet — try again in a moment"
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
    [/^语音识别：「(.+)」已填入输入框$/, function (m) { return "Voice input: “" + m[1] + "” filled in"; }]
  ];

  function resolveLang() {
    try {
      var saved = localStorage.getItem(LANG_KEY);
      if (saved === "en" || saved === "zh") return saved;
    } catch (e) {}
    var nav = (navigator.language || navigator.userLanguage || "").toLowerCase();
    return nav.indexOf("en") === 0 ? "en" : "zh";
  }
  var LANG = resolveLang();
  window.JARVIS_LANG = LANG;
  try { document.documentElement.setAttribute("lang", LANG === "en" ? "en" : "zh-CN"); } catch (e) {}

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
    "）。": ")."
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
      ".ji18n-switch-login{position:fixed;top:14px;right:16px;z-index:9999;" +
      "background:rgba(20,26,38,.85);color:#e8eef7}" +
      /* R5 Fix-C (B-17 ①): 未来主题工作台右栏 324px 玻璃面板顶栏
         （数据 / 我的空间页签）会被右上角 fixed 开关盖住右缘；桌面
         宽度下把开关左移到面板左侧，登录页与子页面（无 .wb-shell）
         保持右上角不动。 */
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
