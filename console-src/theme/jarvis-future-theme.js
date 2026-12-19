/* Jarvis theme overlay — FUTURE theme (0.4.6-future-theme).
   Sits on top of the classic espresso overlay (jarvis-theme.js); loads after it.

   Design contract (owner-approved effect page, final version):
   - Deep blue-black + ice-blue hologram. Workbench becomes three columns:
     LEFT glass panel = the real chat column (real messages, real approval
     cards, real composer — nothing is moved in the DOM, CSS repositions
     the existing .wb-main / .wb-right inside .wb-shell);
     CENTER = holo 小铁 stage (HUD rings + progress arc + central voice
     button); RIGHT glass panel = "数据 / 我的空间" tabs — the data face is
     the console's own right rail content, the space face re-implements the
     classic Boss hub items and activates the REAL nav buttons / chat
     capsules, exactly like jarvis-theme.js does.
   - Theme switch （未来 / 经典） lives in the topbar in BOTH modes and is
     persisted in localStorage; switching reloads the page so the classic
     layout comes back untouched (all future CSS is scoped to body.jf-on).
   - Voice: the central button forwards press-and-hold to the console's
     real .wb-voice-btn （按住说话）. If that button is absent it falls back
     to the browser SpeechRecognition API; if neither exists it shows the
     listening UI and says so honestly in a toast.
   - Progress arc: a MutationObserver watches the chat list — while
     .wb-thinking is present the arc charges towards 90%; when a new bot
     message lands it completes, flashes and resets. Approximation of real
     progress (the backend exposes no percentage), driven by real DOM state.
   - Approval reminder: the space-tab / item number badges show the
     REAL pending-approval count (published by jarvis-theme.js as
     window.JARVIS_TODO from /v1/approvals/summary — the 待办审批 page's
     own number; walkthrough adjudication 2026-11-18). Real approval
     buttons inside the chat light the right panel's amber rim. The
     topbar bell badge is never used as a number source any more: it
     counts synthesized status notifications, not todos.
   - No slogan: the welcome line "我是贾维斯…" is hidden by CSS in this
     theme only (owner's call); the quick-action capsules stay. */
(function () {
  "use strict";

  /* F3 i18n: load the bilingual dictionary asset (guarded, shared
     with jarvis-theme.js — whichever overlay runs first injects it) */
  if (!window.__jarvisI18nLoading) {
    window.__jarvisI18nLoading = true;
    var _i18nScript = document.createElement("script");
    _i18nScript.src = "/theme/jarvis-i18n.js";
    _i18nScript.defer = true;
    (document.head || document.documentElement).appendChild(_i18nScript);
  }

  var MODE_KEY = "jarvis.theme.mode.v1";
  var QUIET_KEY = "jarvis.future.quiet.v1";
  function mode() {
    try { return localStorage.getItem(MODE_KEY) || "future"; } catch (e) { return "future"; }
  }
  var FUTURE = mode() !== "classic";
  if (FUTURE) document.body.classList.add("jf-on");
  if (FUTURE && localStorage.getItem(QUIET_KEY) === "1") document.body.classList.add("jf-quiet");

  /* ============ PWA 状态栏配色（多端线 0.4.6-devices） ============
     P1-1 单浅色主题：theme-color 两态统一为 #FFFFFF，不再按深/浅写。
     藏蓝。这里按 overlay 的实际底色纠正，并用 MutationObserver 守住 mode.ts
     在主题切换时的改写（它只写 meta、不监听 meta，无循环风险）。 */
  var EXPECTED_TC = "#FFFFFF"; /* P1-1 单浅色主题：两态同一浅色 */
  function fixThemeColor() {
    var m = document.querySelector('meta[name="theme-color"]');
    if (m && m.getAttribute("content") !== EXPECTED_TC) m.setAttribute("content", EXPECTED_TC);
  }
  fixThemeColor();
  if (document.head && window.__jarvisObserve) {
    window.__jarvisObserve(document.head, {
      attributes: true, attributeFilter: ["content"], subtree: true,
    }, fixThemeColor);
  }

  function toast(msg) {
    var old = document.querySelector(".jt-toast"); if (old) old.remove();
    var t = document.createElement("div"); t.className = "jt-toast"; t.textContent = msg;
    t.style.zIndex = "400";
    document.body.appendChild(t); setTimeout(function () { t.remove(); }, 2800);
  }

  /* ================= theme switch (both modes) ================= */
  function ensureSwitch() {
    /* R5 Fix-C (R5-20 §3): wb 壳无 .os-topbar，旧宿主恒为 null，
       #jf-switch 从未落地；工作台唯一的切换钮又在被 future CSS
       全藏的 .wb-rail 里，故 future 态切回须清 localStorage。无顶栏
       时把开关挂进未来主题右栏页签行（#jf-tabs，桌面常驻、平板/手机
       随抽屉打开），双向可见可点。 */
    var host = document.querySelector(".os-topbar-actions") || document.querySelector(".os-topbar")
      || document.getElementById("jf-tabs");
    if (!host || document.getElementById("jf-switch")) return;
    var wrap = document.createElement("span"); wrap.className = "jf-switch"; wrap.id = "jf-switch";
    var bf = document.createElement("button"); bf.type = "button"; bf.textContent = "未来";
    bf.className = FUTURE ? "jf-on-btn" : "jf-future-btn";
    var bc = document.createElement("button"); bc.type = "button"; bc.textContent = "经典";
    bc.className = FUTURE ? "jf-classic-btn" : "jf-on-btn";
    bf.addEventListener("click", function () {
      if (FUTURE) return;
      try { localStorage.setItem(MODE_KEY, "future"); } catch (e) {}
      location.reload();
    });
    bc.addEventListener("click", function () {
      if (!FUTURE) return;
      try { localStorage.setItem(MODE_KEY, "classic"); } catch (e) {}
      location.reload();
    });
    wrap.appendChild(bf); wrap.appendChild(bc);
    host.appendChild(wrap);
  }

  if (!FUTURE) {
    /* classic mode: only the switch is injected, nothing else changes */
    var ivC = setInterval(function () { ensureSwitch(); if (document.getElementById("jf-switch")) clearInterval(ivC); }, 400);
    setTimeout(function () { clearInterval(ivC); }, 20000);
    return;
  }

  /* ================= shared real-action helpers (same contract as classic hub) ================= */
  var CAP = {
    search: "帮我查一下今天的天气",
    mail: "帮我写一封邮件",
    remind: "记下来：明天早上提醒我开会",
    bot: "建一个帮我管账的 Bot",
    digest: "今日小结"
  };
  var DAILY = [
    { label: "首页", type: "nav", target: "首页" },
    { label: "操作台", type: "nav", target: "操作台" },
    { label: "待办审批", type: "nav", target: "待办审批", badge: true },
    { label: "任务中心", type: "nav", target: "任务中心" },
    { label: "查资料", type: "skill", target: CAP.search },
    { label: "写邮件", type: "skill", target: CAP.mail },
    { label: "提醒", type: "nav", target: "提醒" },
    { label: "建 Bot", type: "skill", target: CAP.bot },
    { label: "知识中心", type: "nav", target: "知识中心" }
  ];
  /* 27 项裁决（机主走查 §4，2026-11-18 并入 V1.5）：留 13 / 改名 3 /
     合并 4 / 藏深 6 / 降级 1 → 全部 22 项；第三季 F2 再收口：主机命令
     白名单、安装自检（生产预检）为内部条目，撤下机主面板 → 20 项；S3-1 面板
     定版批再对注册表：新增「今日小结」技能条目（#36）→ 21 项，「系统状态
     与诊断」显示名收短为「系统状态」（#34，target 不变）。Fix-A（R4）：
     新增 首页（=工作台）与 用量与成本（→设置页用量锚点）；今日小结
     面板显示名改为别名 晨间简报，目标文本仍为 今日小结 → 23 项；日常 8 → 9。label = 显示名（改名后），
     target = 壳侧栏原名（导航锚点，不许改）。藏深 6 进「高级」折叠组；
     自改确认撤下清单（有提案时由聊天卡顶出，壳侧行为）。 */
  var ALL = [
    { group: "干活", items: [
      { label: "首页", type: "nav", target: "首页" },
      { label: "操作台", type: "nav", target: "操作台" },
      { label: "任务中心", type: "nav", target: "任务中心" },
      { label: "待办审批", type: "nav", target: "待办审批", badge: true },
      { label: "提醒", type: "nav", target: "提醒" },
      { label: "我的文件", type: "nav", target: "工作区文件" },
      { label: "办公室", type: "nav", target: "办公室" }
    ]},
    { group: "本事", items: [
      { label: "能力中心", type: "nav", target: "能力中心" },
      { label: "查资料", type: "skill", target: CAP.search },
      { label: "写邮件", type: "skill", target: CAP.mail },
      { label: "建 Bot", type: "skill", target: CAP.bot }
    ]},
    { group: "管理", items: [
      { label: "知识中心", type: "nav", target: "知识中心" },
      { label: "运行总览", type: "nav", target: "企业总览" },
      { label: "晨间简报", type: "skill", target: CAP.digest },
      { label: "系统设置", type: "nav", target: "系统设置" },
      { label: "用量与成本", type: "nav", target: "用量与成本" },
      { label: "我的账号与安全", type: "nav", target: "我的账号与安全" },
      { label: "数据与备份", type: "nav", target: "备份与迁移" },
      { label: "关于与隐私", type: "nav", target: "关于与隐私" },
      { label: "系统状态", type: "nav", target: "系统状态与诊断" }
    ]},
    { group: "高级", collapsed: true, items: [
      { label: "全部任务与审计", type: "nav", target: "全部任务与审计" },
      { label: "成员与权限", type: "nav", target: "成员与权限" },
      { label: "审批授权", type: "nav", target: "审批签发" }
    ]}
  ];
  /* Fix-A (R4): wb 壳路由表。旧 os 壳寻址（findNavItem 查
     .os-sidebar .os-nav-item、findAllScopeBtn、ensureAllScope）已删除：
     wb 构建中这些元素为 0 个，旧 navTo 每次空轮询 ~10s 后 toast，
     面板导航永不落地（44 类回潮根因）。新 navTo 直调 wb 壳回退
     window.__jarvisNav(page_id)（App.tsx 定义，设 hash + reload），
     无此口时退回 location.hash。键为面板 target 原文。 */
  var TARGET_TO_PAGE = {
    "首页": "workbench",
    "操作台": "ops",
    "任务中心": "TasksAudit",
    "待办审批": "workbench",
    "提醒": "Reminders",
    "工作区文件": "Files",
    "办公室": "Office",
    "能力中心": "CapabilityCenter",
    "知识中心": "Knowledge",
    "企业总览": "Operations",
    "系统设置": "settings",
    "用量与成本": "settings",
    "我的账号与安全": "MyAccountSecurity",
    "备份与迁移": "Backup",
    "关于与隐私": "About",
    "系统状态与诊断": "SystemDiagnostics",
    "全部任务与审计": "TasksAudit",
    "成员与权限": "MembersPermissions",
    "审批签发": "workbench"
  };
  /* 用量与成本 落点为设置页用量小节：跨页跳转带 sessionStorage
     锚点旗标，overlay 初始化 tick 由本函数滚到 #settings-usage；
     已在设置页时 navTo 直接滚。 */
  function scrollPendingAnchor() {
    var want = null;
    try { want = sessionStorage.getItem("jarvis.scroll-anchor"); } catch (e) {}
    if (!want) return;
    /* 单次滚动不可靠：设置页首屏挂载时用量小节已在视口内（短布局），
       初始化 tick 滚了等于没滚、键已消费，200ms 后异步数据撑高页面、
       小节被推到 2700px 外（实测）。改为等稳滚动：元素未挂载则等；
       滚后复核，未入视再滚；连续两次同一位置才算布局已稳、再消键。 */
    var tries = 0, lastTop = null, stable = 0;
    (function tick() {
      var el = document.getElementById(want);
      if (!el) {
        if (++tries < 40) { setTimeout(tick, 250); return; }
        try { sessionStorage.removeItem("jarvis.scroll-anchor"); } catch (e) {}
        return;
      }
      el.scrollIntoView();
      var r = el.getBoundingClientRect();
      if (r.top >= 0 && r.top < window.innerHeight) {
        if (lastTop !== null && Math.abs(r.top - lastTop) < 2) stable++;
        else stable = 0;
        lastTop = r.top;
        if (stable >= 2) {
          try { sessionStorage.removeItem("jarvis.scroll-anchor"); } catch (e) {}
          return;
        }
      } else {
        stable = 0;
        lastTop = r.top;
      }
      if (++tries < 40) setTimeout(tick, 400);
      else { try { sessionStorage.removeItem("jarvis.scroll-anchor"); } catch (e) {} }
    })();
  }
  /* 等待态小工具：仅供 ensureSpaceFallback 的 FAB 等待 .wb-right
     渲染（wb 真实元素）。旧 navTo 的轮询已删，此函数不再用于导航。 */
  function setItemWaiting(btn, on) {
    if (!btn) return;
    btn.classList.toggle("jf-waiting", !!on);
    if (on) { btn.setAttribute("aria-busy", "true"); btn.dataset.jfWaiting = "1"; }
    else { btn.removeAttribute("aria-busy"); delete btn.dataset.jfWaiting; }
  }
  /* Fix-A (R4): 有界等待导航已随旧壳寻址一并删除——wb 壳路由为
     即时 hash 跳转，不再轮询不存在的侧栏按钮。 */
  function navTo(label, anchorBtn, done) {
    var page = TARGET_TO_PAGE[label];
    if (!page) {
      toast("入口「" + label + "」没有对应的页面");
      if (done) done(false);
      return;
    }
    if (label === "用量与成本") {
      try { sessionStorage.setItem("jarvis.scroll-anchor", "settings-usage"); } catch (e) {}
    }
    var target = "#/p/" + page;
    if (typeof window.__jarvisNav === "function") window.__jarvisNav(page);
    else location.hash = target;
    if (done) done(true);
    /* 已在目标页时 __jarvisNav 不 reload，直接滚锚点；跨页时 reload
       后由初始化 tick 的 scrollPendingAnchor() 接手。 */
    if (location.hash === target) setTimeout(scrollPendingAnchor, 400);
  }
  function fillComposer(text) {
    var ta = document.querySelector(".wb-composer textarea");
    if (!ta) return false;
    var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
    setter.call(ta, text);
    ta.dispatchEvent(new Event("input", { bubbles: true }));
    ta.focus();
    return true;
  }
  function skillTo(text) {
    function attempt() {
      var btns = document.querySelectorAll(".wb-tries button, .wb-first-open button, .wb-intro button");
      for (var i = 0; i < btns.length; i++) {
        var btx = btns[i].textContent.trim();
        if (btx === text || (window.JARVIS_I18N_REV || {})[btx] === text) { btns[i].click(); return true; }
      }
      return false;
    }
    if (document.querySelector(".wb-shell")) {
      if (attempt()) return;
      /* already on the workbench with a live composer: fill immediately
         instead of the classic hub's nav-and-poll detour (~3.2s) */
      if (fillComposer(text)) { toast("已把「" + text + "」填进输入框，发送即可"); return; }
    }
    /* Fix-A (R4): 去掉误调 navTo("操作台")——不在工作台时把文本暂存
       sessionStorage 后回工作台，工作台挂载时填入（__jarvisNav 会
       reload，轮询 interval 跨页即死，旧轮询不可达）。 */
    try { sessionStorage.setItem("jarvis.pending-composer", text); } catch (e) {}
    if (typeof window.__jarvisNav === "function") window.__jarvisNav("workbench");
    else location.hash = "#/p/workbench";
    toast("已回工作台，「" + text + "」会填进输入框");
  }

  /* R5 Fix-C (A-19): 未来主题退出登录，与经典主题 Boss 面板同口径——
     单会话 POST /v1/auth/logout（吊销本次 token 及 refresh_token），
     绝不调 logout-all（退出全部设备只在「我的账号与安全」页内自选）。 */
  function signOut() {
    var token = "", refresh = "";
    try {
      var raw = localStorage.getItem("jarvis.session") || sessionStorage.getItem("jarvis.session.tab") || "";
      var s = raw ? JSON.parse(raw) : null;
      if (s) { token = s.token || ""; refresh = s.refreshToken || ""; }
    } catch (e) {}
    function finish() {
      try {
        localStorage.removeItem("jarvis.session");
        sessionStorage.removeItem("jarvis.session.tab");
      } catch (e) {}
      location.reload();
    }
    if (!token) { finish(); return; }
    var body = {};
    if (refresh) body.refresh_token = refresh;
    fetch("/v1/auth/logout", {
      method: "POST",
      headers: { "Content-Type": "application/json",
                 "X-Jarvis-Token": "Bearer " + token,
                 "Authorization": "Bearer " + token },
      body: JSON.stringify(body)
    }).then(finish, finish);
  }

  /* ================= topbar status + quiet ================= */
  var clockTimer = null;
  function ensureStatus() {
    var host = document.querySelector(".os-topbar-actions");
    if (!host || document.getElementById("jf-status")) return;
    var s = document.createElement("span"); s.className = "jf-status"; s.id = "jf-status";
    var sec = document.createElement("span"); sec.className = "jf-secure"; sec.textContent = "SECURE LINK · ENCRYPTED";
    var on = document.createElement("span"); on.className = "jf-online"; on.textContent = "ONLINE";
    var ck = document.createElement("span"); ck.className = "jf-clock"; ck.id = "jf-clock"; ck.textContent = "--:--:--";
    var qb = document.createElement("button"); qb.type = "button"; qb.className = "jf-quiet-btn"; qb.id = "jf-quiet-btn";
    qb.textContent = document.body.classList.contains("jf-quiet") ? "安静 · 开" : "安静";
    qb.addEventListener("click", function () {
      var on2 = document.body.classList.toggle("jf-quiet");
      try { localStorage.setItem(QUIET_KEY, on2 ? "1" : "0"); } catch (e) {}
      qb.textContent = on2 ? "安静 · 开" : "安静";
    });
    s.appendChild(sec); s.appendChild(on); s.appendChild(ck); s.appendChild(qb);
    host.appendChild(s);
    function tick() {
      var d = new Date();
      function p(n) { return (n < 10 ? "0" : "") + n; }
      ck.textContent = p(d.getUTCHours()) + ":" + p(d.getUTCMinutes()) + ":" + p(d.getUTCSeconds()) + " UTC";
    }
    tick();
    if (clockTimer) clearInterval(clockTimer);
    clockTimer = setInterval(tick, 1000);
  }

  /* ================= center stage ================= */
  var ARC_C = 2 * Math.PI * 46; /* r=46 in a 120 viewBox */
  function buildStage() {
    var shell = document.querySelector(".wb-shell");
    if (!shell || document.getElementById("jf-stage")) return;
    var st = document.createElement("div"); st.id = "jf-stage";
    st.innerHTML =
      '<div class="jf-hud">' +
        '<svg class="jf-rings" viewBox="0 0 120 130" aria-hidden="true">' +
          '<g class="jf-ring-a" fill="none" stroke="rgba(111,211,255,.5)" stroke-width=".7">' +
            '<circle cx="60" cy="65" r="57" stroke-dasharray="4 5"/>' +
            '<circle cx="60" cy="65" r="52" stroke-dasharray="1 7" stroke="rgba(111,211,255,.35)"/>' +
          '</g>' +
          '<g class="jf-ring-b" fill="none" stroke="rgba(56,182,232,.4)" stroke-width=".7">' +
            '<circle cx="60" cy="65" r="49" stroke-dasharray="14 9"/>' +
          '</g>' +
          '<circle class="jf-arc" id="jf-arc" cx="60" cy="65" r="46" fill="none" stroke="#7FB8D8" stroke-width="2.2" stroke-linecap="round" transform="rotate(-90 60 65)" stroke-dasharray="' + ARC_C.toFixed(1) + '" stroke-dashoffset="' + ARC_C.toFixed(1) + '"/>' +
        '</svg>' +
        '<div class="jf-mascot-wrap"><img src="/jarvis-soft-companion.png" alt="JARVIS 吉祥物 B · 蛋形小伙伴"></div>' +
        '<div class="jf-mood">?</div>' +
      '</div>' +
      '<div class="jf-base"></div>' +
      '<div class="jf-voice-zone">' +
        '<button type="button" id="jf-voice" aria-label="按住说话">' +
          '<span class="jf-bar"></span><span class="jf-bar"></span><span class="jf-bar"></span><span class="jf-bar"></span><span class="jf-bar"></span>' +
        '</button>' +
        '<div class="jf-voice-hint" id="jf-voice-hint">按 住 说 话</div>' +
      '</div>';
    shell.appendChild(st);
    wireVoice(st);
  }

  /* ================= voice: forward to the real voice button ================= */
  var recog = null;
  var voiceHold = false;      /* user is holding the central voice button */
  var voiceRemote = "";       /* last state mirrored from the backend session */
  function setListening(onState) {
    var st = document.getElementById("jf-stage");
    if (st) st.classList.toggle("is-listening", onState);
    var hint = document.getElementById("jf-voice-hint");
    if (hint && !voiceRemote) hint.textContent = onState ? "正 在 聆 听" : "按 住 说 话";
  }
  /* V1 语音状态联动：后端会话状态机（/v1/voice/status 的 session.state）
     映射到中央语音钮的四态——已唤醒等开口（awake，显聆听波形）/
     转写（transcribing）/ 思考（thinking）/ 播报（speaking）。
     listening 是常听待机（等唤醒词、无人在说），按 R6-W05 不显波形、
     不写「正在聆听」。轮询失败静默跳过，按住说话的本地镜像优先
     （voiceHold 期间不让远端状态抢显示）。 */
  function applyVoiceState(state) {
    var st = document.getElementById("jf-stage");
    if (!st) return;
    var hint = document.getElementById("jf-voice-hint");
    st.classList.toggle("is-speaking", state === "speaking");
    if (voiceHold) return;
    voiceRemote = state || "";
    if (state === "awake") {
      /* R6 closing fix A (W05): 只有已唤醒等开口（真在听命令）才显聆听
         波形；listening 是常听待机，不显波形、不写「正在聆听」。 */
      st.classList.add("is-listening");
      if (hint) hint.textContent = "我 在 呢，请 说";
    } else if (state === "listening") {
      st.classList.remove("is-listening");
      if (hint) hint.textContent = "按 住 说 话";
    } else if (state === "transcribing" || state === "thinking") {
      st.classList.remove("is-listening");
      if (hint) hint.textContent = state === "transcribing" ? "正 在 识 别" : "思 考 中";
    } else if (state === "speaking") {
      st.classList.remove("is-listening");
      if (hint) hint.textContent = "正 在 播 报";
    } else {
      st.classList.remove("is-listening");
      voiceRemote = "";
      if (hint) hint.textContent = "按 住 说 话";
    }
  }
  function voiceSessionToken() {
    try {
      var raw = localStorage.getItem("jarvis.session") || sessionStorage.getItem("jarvis.session.tab") || "";
      var s = raw ? JSON.parse(raw) : null;
      return s && typeof s.token === "string" ? s.token : "";
    } catch (e) { return ""; }
  }
  setInterval(function () {
    if (!document.body || !document.body.classList.contains("jf-on")) return;
    var voiceToken = voiceSessionToken();
    if (!voiceToken) return;
    fetch("/v1/voice/status", { credentials: "same-origin",
      headers: { "X-Jarvis-Token": "Bearer " + voiceToken,
                 "Authorization": "Bearer " + voiceToken } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data && data.session) applyVoiceState(data.session.state || "");
      })
      .catch(function () { /* 状态拿不到就保持本地镜像，不报错 */ });
  }, 3000);
  function wireVoice(st) {
    var btn = st.querySelector("#jf-voice");
    var holding = false;
    function down(ev) {
      ev.preventDefault();
      if (holding) return; holding = true; voiceHold = true;
      var real = document.querySelector(".wb-voice-btn");
      if (real) {
        setListening(true);
        ["pointerdown", "mousedown"].forEach(function (type) {
          real.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true }));
        });
        return;
      }
      var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SR) {
        try {
          recog = new SR(); recog.lang = "zh-CN"; recog.interimResults = false;
          recog.onresult = function (e) {
            var text = e.results[0][0].transcript;
            if (fillComposer(text)) toast("语音识别：「" + text + "」已填入输入框");
          };
          recog.onend = function () { setListening(false); recog = null; };
          recog.onerror = function () { setListening(false); recog = null; };
          recog.start(); setListening(true); return;
        } catch (e) { /* fall through */ }
      }
      setListening(true);
      setTimeout(function () {
        setListening(false);
        toast("这台机器上没找到可用的语音入口（真机语音钮未渲染、浏览器也不支持语音识别）");
      }, 2200);
    }
    function up() {
      if (!holding) return; holding = false; voiceHold = false;
      var real = document.querySelector(".wb-voice-btn");
      if (real) {
        ["pointerup", "mouseup", "click"].forEach(function (type) {
          real.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true }));
        });
        setTimeout(function () { setListening(false); }, 600);
      }
      if (recog) { try { recog.stop(); } catch (e) {} }
    }
    btn.addEventListener("pointerdown", down);
    window.addEventListener("pointerup", up);
    btn.addEventListener("pointerleave", function () { if (holding && recog) up(); });
  }

  /* 待办角标跟随 jarvis-theme.js 的 JARVIS_TODO 轮询（15s）刷新 */
  setInterval(function () {
    if (document.body && document.body.classList.contains("jf-on")) syncApproval();
  }, 5000);

  /* ================= right panel: tabs + my space ================= */
  var rightTab = "data", spaceFace = "daily";
  function todoCount() {
    var t = window.JARVIS_TODO;
    return (t && typeof t.count === "number") ? t.count : null;
  }
  function makeSpaceItem(it) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "jf-space-item";
    var s = document.createElement("span"); s.textContent = it.label; b.appendChild(s);
    if (it.badge) {
      var bd = document.createElement("span"); bd.className = "jf-item-badge jf-badge-slot";
      bd.style.display = "none"; b.appendChild(bd);
    }
    b.addEventListener("click", function () {
      if (it.type === "nav") {
        /* F5: stay on the space face while the real nav button is
           still rendering (the item shows the waiting state); only
           switch back to the data face once the click has landed. */
        navTo(it.target, b, function (ok) {
          if (ok) { document.body.classList.remove("jf-space-open"); showTab("data"); }
        });
      } else {
        /* 选 skill 后回数据面时须一并清掉 jf-space-open，否则 class
           残留、面板实际已藏，FAB 再点会误判为“已开”而只清 class、
           面板打不开（平板 skill 交替 fail 即此因）。与 nav 分支回调一致。 */
        document.body.classList.remove("jf-space-open");
        showTab("data");
        skillTo(it.target);
      }
    });
    return b;
  }
  function buildSpace(host) {
    var box = document.createElement("div"); box.className = "jf-space"; box.id = "jf-space"; box.style.display = "none";
    var seg = document.createElement("div"); seg.className = "jf-space-seg";
    /* R6 closing fix A (W13 同型)：未来主题我的空间 tab 同样标签/数字
       分 span，数字大于标签（见 jarvis-future-theme.css）。 */
    function segBtn(label, count) {
      var b = document.createElement("button"); b.type = "button";
      var l = document.createElement("span"); l.className = "jt-seg-label"; l.textContent = label;
      var c = document.createElement("span"); c.className = "jt-seg-count"; c.textContent = count;
      b.appendChild(l); b.appendChild(c); return b;
    }
    var dBtn = segBtn("日常", "9");
    var aBtn = segBtn("全部", "23");
    dBtn.addEventListener("click", function () { setSpaceFace("daily"); });
    aBtn.addEventListener("click", function () { setSpaceFace("all"); });
    seg.appendChild(dBtn); seg.appendChild(aBtn); box.appendChild(seg);
    var daily = document.createElement("div"); daily.className = "jf-space-grid"; daily.id = "jf-space-daily";
    DAILY.forEach(function (it) { daily.appendChild(makeSpaceItem(it)); });
    box.appendChild(daily);
    var all = document.createElement("div"); all.id = "jf-space-all"; all.style.display = "none";
    ALL.forEach(function (g) {
      var lab = document.createElement("div"); lab.className = "jf-space-label"; lab.textContent = g.group;
      all.appendChild(lab);
      var list = document.createElement("div"); list.className = "jf-space-list";
      g.items.forEach(function (it) { list.appendChild(makeSpaceItem(it)); });
      if (g.collapsed) {
        list.style.display = "none";
        lab.classList.add("jf-space-label-toggle");
        lab.textContent = g.group + " · 点开";
        lab.addEventListener("click", function () {
          var open = list.style.display !== "none";
          list.style.display = open ? "none" : "";
          lab.textContent = g.group + (open ? " · 点开" : " · 收起");
        });
      }
      all.appendChild(list);
    });
    box.appendChild(all);
    /* R5 Fix-C (A-19 + F10): 未来主题此前无退出路径（经典主题 Boss 面板
       有 Sign out，未来主题无）；页脚补退出登录与打印。 */
    var foot = document.createElement("div"); foot.className = "jf-space-foot";
    var printBtn = document.createElement("button"); printBtn.type = "button";
    printBtn.className = "jf-space-foot-btn"; printBtn.textContent = "打印";
    printBtn.addEventListener("click", function () { window.print(); });
    var loBtn = document.createElement("button"); loBtn.type = "button";
    loBtn.className = "jf-space-foot-btn jf-space-logout"; loBtn.textContent = "退出登录";
    loBtn.addEventListener("click", function () { signOut(); });
    foot.appendChild(printBtn); foot.appendChild(loBtn);
    box.appendChild(foot);
    box._dBtn = dBtn; box._aBtn = aBtn;
    host.appendChild(box);
    setSpaceFace("daily");
    return box;
  }
  function setSpaceFace(f) {
    spaceFace = f;
    var box = document.getElementById("jf-space"); if (!box) return;
    var d = document.getElementById("jf-space-daily"), a = document.getElementById("jf-space-all");
    if (d) d.style.display = f === "daily" ? "" : "none";
    if (a) a.style.display = f === "all" ? "" : "none";
    box._dBtn.classList.toggle("jf-seg-on", f === "daily");
    box._aBtn.classList.toggle("jf-seg-on", f === "all");
  }
  function showTab(which) {
    rightTab = which;
    var body = document.querySelector(".wb-right-body");
    var space = document.getElementById("jf-space");
    var tD = document.getElementById("jf-tab-data"), tS = document.getElementById("jf-tab-space");
    if (body) body.style.display = which === "data" ? "" : "none";
    if (space) space.style.display = which === "space" ? "" : "none";
    if (tD) tD.classList.toggle("jf-tab-on", which === "data");
    if (tS) tS.classList.toggle("jf-tab-on", which === "space");
  }
  function buildTabs() {
    var right = document.querySelector(".wb-right");
    if (!right || document.getElementById("jf-tabs")) return;
    var tabs = document.createElement("div"); tabs.className = "jf-tabs"; tabs.id = "jf-tabs";
    var tD = document.createElement("button"); tD.type = "button"; tD.id = "jf-tab-data"; tD.textContent = "数据"; tD.className = "jf-tab-on";
    var tS = document.createElement("button"); tS.type = "button"; tS.id = "jf-tab-space"; tS.textContent = "我的空间";
    var bd = document.createElement("span"); bd.className = "jf-tab-badge"; bd.id = "jf-tab-badge"; bd.style.display = "none";
    tS.appendChild(bd);
    tD.addEventListener("click", function () { showTab("data"); });
    tS.addEventListener("click", function () { showTab("space"); });
    tabs.appendChild(tD); tabs.appendChild(tS);
    right.insertBefore(tabs, right.firstChild);
    buildSpace(right);
  }

  /* F5 fixed-entry guarantee: the tabs above live inside .wb-right,
     which the classic stylesheet hides below the 1100px three-column
     breakpoint — on tablets (768/1024) the space face existed in the
     DOM but no visible entry could reach it, and the classic Boss
     card is suppressed under jf-on. A fixed fallback button (CSS
     shows it only in the 481–1099px band) opens the right panel as
     an overlay drawer there; if .wb-right has not rendered yet, the
     click queues with waiting feedback for up to ~10s. */
  function ensureSpaceFallback() {
    if (!document.body.classList.contains("jf-on")) return;
    if (document.getElementById("jf-space-fab")) return;
    var fab = document.createElement("button");
    fab.type = "button"; fab.id = "jf-space-fab"; fab.className = "jf-space-fab";
    fab.textContent = "我的空间";
    var bd = document.createElement("span"); bd.className = "jf-tab-badge"; bd.id = "jf-fab-badge"; bd.style.display = "none";
    fab.appendChild(bd);
    fab.addEventListener("click", function () {
      /* 按面板实际可见性开关，不只信 body class：skill 点选回数据面时
         曾不清 class（已在 makeSpaceItem 补清），任何残留失同步都会让
         FAB 每隔一次点按无反应——以 #jf-space 实际可见为准。 */
      var space = document.getElementById("jf-space");
      var visiblyOpen = document.body.classList.contains("jf-space-open") &&
        !!space && space.style.display !== "none" &&
        space.getBoundingClientRect().width > 0;
      if (visiblyOpen) {
        document.body.classList.remove("jf-space-open");
        return;
      }
      document.body.classList.remove("jf-space-open");
      var tries = 0;
      setItemWaiting(fab, true);
      var iv = setInterval(function () {
        tries++;
        var right = document.querySelector(".wb-right");
        if (right) {
          clearInterval(iv);
          setItemWaiting(fab, false);
          buildTabs();
          document.body.classList.add("jf-space-open");
          showTab("space");
        } else if (tries > 150) { /* entry queue: up to ~30s at 200ms —
             the shell itself may still be loading under slow 3G; the
             ~10s bound applies to nav-item clicks, not to the entry
             shell's first render. */
          clearInterval(iv);
          setItemWaiting(fab, false);
          toast("「我的空间」还没加载出来，请稍后再点一次");
        }
      }, 200);
    });
    document.body.appendChild(fab);
  }

  /* ================= approval reminder + badges ================= */
  function approvalSignal() {
    var count = todoCount();
    var btns = document.querySelectorAll(
      ".wb-chat button, .wb-inbox-item button, .wb-main button");
    var pending = 0;
    btns.forEach(function (b) {
      var t = b.textContent.trim();
      if (t === "批准" || t === "同意" || t === "确认执行" || t === "通过" ||
          t === "Approve" || t === "Agree" || t === "Confirm & Run") pending++;
    });
    return { count: count, pendingButtons: pending };
  }
  function syncApproval() {
    var sig = approvalSignal();
    /* the amber rim means "an approval is waiting on screen" — real
       approval buttons only. The number badges show the real pending
       count from /v1/approvals/summary (window.JARVIS_TODO); until the
       first poll lands they stay hidden rather than show a wrong
       number. */
    document.body.classList.toggle("jf-has-approval", sig.pendingButtons > 0);
    var show = sig.count !== null && sig.count > 0;
    var bd = document.getElementById("jf-tab-badge");
    if (bd) {
      bd.textContent = show ? String(sig.count) : "";
      bd.style.display = show ? "" : "none";
    }
    var fbd = document.getElementById("jf-fab-badge");
    if (fbd) {
      fbd.textContent = show ? String(sig.count) : "";
      fbd.style.display = show ? "" : "none";
    }
    document.querySelectorAll(".jf-badge-slot").forEach(function (el) {
      el.textContent = show ? String(sig.count) : "";
      el.style.display = show ? "" : "none";
    });
  }

  /* ================= progress arc + mascot moods ================= */
  var arcTimer = null, arcVal = 0, wasBusy = false, lastBotCount = 0;
  function setArc(v) {
    arcVal = v;
    var arc = document.getElementById("jf-arc");
    if (arc) arc.style.strokeDashoffset = String(ARC_C * (1 - v));
  }
  function startArc() {
    stopArc();
    setArc(0.02);
    var started = Date.now();
    arcTimer = setInterval(function () {
      var t = (Date.now() - started) / 7000;
      setArc(Math.min(0.9, 0.02 + 0.88 * (1 - Math.pow(1 - Math.min(t, 1), 2))));
    }, 120);
  }
  function stopArc() { if (arcTimer) { clearInterval(arcTimer); arcTimer = null; } }
  function finishArc() {
    stopArc();
    setArc(1);
    var st = document.getElementById("jf-stage");
    if (st) {
      st.classList.add("is-flash", "is-done");
      setTimeout(function () { st.classList.remove("is-flash", "is-done"); setArc(0); }, 1100);
    } else setArc(0);
  }
  function confuse() {
    var st = document.getElementById("jf-stage");
    if (!st) return;
    st.classList.add("is-confused");
    setTimeout(function () { st.classList.remove("is-confused"); }, 2600);
  }
  function watchChat() {
    var list = document.querySelector(".wb-chat-list");
    if (!list || list.dataset.jfWatch) return;
    list.dataset.jfWatch = "1";
    lastBotCount = list.querySelectorAll(".wb-msg-bot").length;
    var pending = false;
    function onChatMutations() {
      if (pending) return; pending = true;
      setTimeout(function () {
        pending = false;
        var busy = !!list.querySelector(".wb-thinking");
        var st = document.getElementById("jf-stage");
        if (st) st.classList.toggle("is-busy", busy);
        if (busy && !wasBusy) startArc();
        if (!busy && wasBusy) {
          var bots = list.querySelectorAll(".wb-msg-bot").length;
          if (bots > lastBotCount) {
            finishArc();
            var last = list.querySelectorAll(".wb-msg-bot");
            var txt = last.length ? last[last.length - 1].innerText : "";
            if (/没太听懂|没听懂|无法理解|换个说法/.test(txt)) confuse();
          } else stopArc(), setArc(0);
          lastBotCount = bots;
        }
        wasBusy = busy;
        /* native voice confirm bar mirrors listening state.
           R6 closing fix A (W05 追补)：.wb-voice-confirm 唯一的常驻实例是
           Workbench ContractFixtures 里 <div hidden> 的空壳（供合约测试
           找 class 用），querySelector 恒能命中；旧写法每次消息列表变动
           都 setListening(true)，把静默态又推回「正在聆听」波形（本轮复验
           实测：后端 off、applyVoiceState 已正确置「按住说话」，仍被观察者
           推回 is-listening +「正在聆听」）。只在确认条真实可见（有布局盒）
           时才镜像；真在按住时 down() 本来就会调 setListening(true)。 */
        var vc = document.querySelector(".wb-voice-confirm");
        if (vc && vc.getClientRects().length) setListening(true);
        syncApproval();
      }, 150);
    }
    /* F-04: SPA 换列表时退订旧观察，旧版 observer 永不 disconnect（泄漏）。 */
    if (watchChat._off) watchChat._off();
    watchChat._off = window.__jarvisObserve(list, { childList: true, subtree: true }, onChatMutations);
  }

  /* ================= idle dimming ================= */
  var dimTimer = null;
  function armDim() {
    document.body.classList.remove("jf-dim");
    if (dimTimer) clearTimeout(dimTimer);
    dimTimer = setTimeout(function () {
      if (!document.body.classList.contains("jf-quiet")) document.body.classList.add("jf-dim");
    }, 6000);
  }
  ["pointermove", "pointerdown", "keydown"].forEach(function (ev) {
    document.addEventListener(ev, function () { if (document.body.classList.contains("jf-on")) armDim(); }, { passive: true });
  });

  /* ================= G8: future wide-desktop status strip =================
     G1 的 UsageFigure / HealthBar 挂在 .wb-rail-bottom 里；P0-1 (Wave 2) 后
     未来主题桌面 >=1100px 时 .wb-rail 改为左侧玻璃面板（不再 display:none），
     两数字仍按本节移入 #jf-rail-strip（.wb-shell 内、中央舞台顶部）。 */
  var RAIL_STRIP_MIN = 1100;
  var railStripResizeTimer = null;
  function railStripActive() {
    return document.body && document.body.classList.contains("jf-on") &&
      window.innerWidth >= RAIL_STRIP_MIN;
  }
  function ensureRailStrip() {
    var shell = document.querySelector(".wb-shell");
    var railBottom = document.querySelector(".wb-rail-bottom");
    var usage = document.querySelector(".wb-usage-figure");
    var health = document.querySelector(".wb-health-bar");
    var strip = document.getElementById("jf-rail-strip");
    if (!railStripActive()) {
      /* 窄屏/经典：先把两数字移回栏底原位，再撤掉空条带（绝不在条带
         仍装着节点时 remove 它，否则节点会随条带一起离树）。 */
      if (railBottom) {
        var boss = railBottom.querySelector(".wb-boss-card");
        [usage, health].forEach(function (node) {
          if (node && node.parentNode !== railBottom) {
            if (boss) railBottom.insertBefore(node, boss);
            else railBottom.appendChild(node);
          }
        });
      }
      if (strip && !strip.hasChildNodes()) strip.remove();
      return;
    }
    if (!shell || !railBottom || !usage || !health) return;
    if (!strip) {
      strip = document.createElement("div");
      strip.id = "jf-rail-strip";
      strip.setAttribute("aria-label", "用量与主机健康");
      shell.appendChild(strip);
    }
    /* 用量在前、健康在后：用量插到条带首位，健康追加到末位。 */
    if (usage.parentNode !== strip) strip.insertBefore(usage, strip.firstChild);
    if (health.parentNode !== strip) strip.appendChild(health);
  }
  window.addEventListener("resize", function () {
    if (railStripResizeTimer) clearTimeout(railStripResizeTimer);
    railStripResizeTimer = setTimeout(ensureRailStrip, 150);
  });

  /* ================= boot / keep-alive under SPA re-renders ================= */
  var tickPending = false;
  function ensureAll() {
    ensureSwitch(); ensureStatus(); buildStage(); buildTabs(); ensureSpaceFallback(); watchChat(); syncApproval(); scrollPendingAnchor(); ensureRailStrip();
  }
  function onBodyMutations() {
    if (tickPending) return; tickPending = true;
    setTimeout(function () { tickPending = false; ensureAll(); }, 200);
  }
  function boot() {
    ensureAll(); armDim();
    if (document.body) window.__jarvisObserve(document.body, { childList: true, subtree: true }, onBodyMutations);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
