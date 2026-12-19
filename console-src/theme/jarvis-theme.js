/* Jarvis theme overlay v2 — Boss hub ("我的空间") for the real console.
   Builds on v1 (espresso/copper + right-click groups in the Bot rail).

   What v2 does, honestly scoped:
   - The global function sidebar (.os-sidebar) is hidden by CSS; its real
     nav buttons stay in the DOM and the Boss panel activates them with
     real DOM clicks, so every panel "function" item performs the real
     navigation of the real console. Nothing here is a fake link.
   - "Skill" items （本事） go back to the workbench chat and click the
     real quick-action capsules the console itself renders
     （帮我查一下今天的天气 / 帮我写一封邮件 / 记下来… / 建一个帮我管账的 Bot).
     If the capsules are not on screen (chat already started), the text
     is filled into the real composer instead and a toast says so.
   - The Boss badge and the 待办审批 tile badge show the REAL pending
     approval count from /v1/approvals/summary — the same number the
     待办审批 page itself shows. (Walkthrough adjudication 2026-11-18:
     badges must equal the real todo count. The old design mirrored the
     topbar bell badge, which counts synthesized status notifications —
     that made 待办审批 wear a notification count, e.g. badge 2 while
     the approvals page said 0. Bell mirroring is gone.)
   - The topbar bell itself is hygienically filtered here: the shell
     synthesizes a developer-class alert （审计证据链 evidence status)
     into the owner's bell from /v1/ready. That signal belongs on the
     系统状态与诊断 page (which reads /v1/ready itself, unaffected);
     this overlay hides that one item in the bell panel and subtracts
     it from the bell badge, so owner-visible numbers only count
     owner-facing items.
   - Page-title fallback repair: the shell's page-meta map has no
     `allowlist` entry, so the allowlist page header falls back to
     企业总览. The overlay rewrites that one header when the allowlist
     page is on screen (dist itself is never rebuilt).
   - Groups (v3, 补缺口轮): persisted in the real backend
     (/v1/workbench/groups + /bots, per-account SQLite). localStorage is
     only a cache/fallback: on first load, legacy localStorage groups are
     migrated once via POST /v1/workbench/migrate; if the backend is
     unreachable the rail silently keeps working on localStorage. */
(function () {
  "use strict";

  /* ================= F-04 MutationObserver 注册表 =================
     全 overlay（theme / i18n / future）共用：同 target + 同 options
     签名只建一个 MutationObserver 并分发给多个 handler，构造点全仓
     只此一处。返回 unsubscribe；handler 全退订时断开观察。 */
  var moEntries = [];
  window.__jarvisObserve = function (target, options, handler) {
    var sig = JSON.stringify(options, Object.keys(options).sort());
    for (var i = 0; i < moEntries.length; i++) {
      var e = moEntries[i];
      if (e.target === target && e.sig === sig) {
        e.handlers.push(handler);
        return function () { moUnsubscribe(e, handler); };
      }
    }
    var entry = { target: target, sig: sig, handlers: [handler], obs: null };
    entry.obs = new MutationObserver(function (records) {
      entry.handlers.slice().forEach(function (h) {
        try { h(records); } catch (err) { console.error("[jarvisObserve]", err); }
      });
    });
    entry.obs.observe(target, options);
    moEntries.push(entry);
    return function () { moUnsubscribe(entry, handler); };
  };
  function moUnsubscribe(entry, handler) {
    var ix = entry.handlers.indexOf(handler);
    if (ix >= 0) entry.handlers.splice(ix, 1);
    if (!entry.handlers.length) {
      entry.obs.disconnect();
      var ex = moEntries.indexOf(entry);
      if (ex >= 0) moEntries.splice(ex, 1);
    }
  }

  /* ================= F3 i18n: load the bilingual dictionary asset ==
     (console/theme/jarvis-i18n.js — key surfaces only; guarded so the
     future overlay's identical loader is a no-op) */
  if (!window.__jarvisI18nLoading) {
    window.__jarvisI18nLoading = true;
    var _i18nScript = document.createElement("script");
    _i18nScript.src = "/theme/jarvis-i18n.js";
    _i18nScript.defer = true;
    (document.head || document.documentElement).appendChild(_i18nScript);
  }

  /* ================= groups: backend-first, localStorage fallback ===== */
  var KEY = "jarvis.theme.groups.v1";
  var MIGRATED_KEY = "jarvis.theme.groups.migrated.v1";
  var cache = null;      /* last known group list (backend shape) */
  var botsCache = [];    /* last known bot list (for group membership) */
  var backendOk = false;
  function load() {
    if (cache) return cache;
    try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function save(groups) {
    cache = groups;
    try { localStorage.setItem(KEY, JSON.stringify(groups)); } catch (e) {}
  }
  function sessionToken() {
    try {
      var s = JSON.parse(localStorage.getItem("jarvis.session") || "{}");
      return s.token || s.access_token || "";
    } catch (e) { return ""; }
  }
  function api(path, opts) {
    var t = sessionToken();
    if (!t) return Promise.resolve(null);
    var o = opts || {};
    o.headers = { "Content-Type": "application/json",
                  "X-Jarvis-Token": "Bearer " + t,
                  "Authorization": "Bearer " + t };
    return fetch(path, o).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.status === 204 ? {} : r.json();
    }).catch(function () { return null; });
  }
  var syncInFlight = false;
  var lastSyncSig = "";
  function syncFromBackend() {
    if (syncInFlight) return Promise.resolve();
    syncInFlight = true;
    return api("/v1/workbench/groups").then(function (res) {
      if (!res || !Array.isArray(res.groups)) return;
      backendOk = true;
      var local = load();
      if (res.groups.length === 0 && local.length > 0 &&
          !localStorage.getItem(MIGRATED_KEY)) {
        /* one-time migration of legacy localStorage groups */
        return api("/v1/workbench/migrate", {
          method: "POST",
          body: JSON.stringify({ groups: local.map(function (g) {
            return { id: g.id, name: g.name, folded: !!g.folded };
          }) })
        }).then(function () {
          try { localStorage.setItem(MIGRATED_KEY, "1"); } catch (e) {}
          return api("/v1/workbench/groups").then(function (res2) {
            if (res2 && Array.isArray(res2.groups)) { save(res2.groups); renderGroups(); }
          });
        });
      }
      try { localStorage.setItem(MIGRATED_KEY, "1"); } catch (e) {}
      return api("/v1/workbench/bots").then(function (bres) {
        if (bres && Array.isArray(bres.bots)) botsCache = bres.bots;
        /* Only touch storage/DOM when something actually changed;
           re-rendering on every sync used to retrigger the mutation
           observer and sustain a request loop. */
        var sig = JSON.stringify(res.groups) + "|" + JSON.stringify(botsCache);
        if (sig !== lastSyncSig) {
          lastSyncSig = sig;
          save(res.groups); renderGroups();
        }
      });
    }).then(function () { syncInFlight = false; },
            function () { syncInFlight = false; });
  }
  function toast(msg) {
    var old = document.querySelector(".jt-toast"); if (old) old.remove();
    var t = document.createElement("div"); t.className = "jt-toast"; t.textContent = msg;
    document.body.appendChild(t); setTimeout(function () { t.remove(); }, 2600);
  }
  function closeMenu() { var m = document.querySelector(".jt-menu"); if (m) m.remove(); }

  function renderGroups() {
    var host = document.getElementById("jt-groups"); if (!host) return;
    var groups = load(); host.innerHTML = "";
    groups.forEach(function (g) {
      var wrap = document.createElement("div"); wrap.className = "jt-group";
      var head = document.createElement("button");
      head.type = "button"; head.className = "jt-group-head"; head.dataset.gid = g.id;
      head.textContent = (g.folded ? "▸ " : "▾ ") + g.name;
      head.addEventListener("click", function () {
        var gs = load(); var it = gs.find(function (x) { return x.id === g.id; });
        if (it) {
          it.folded = !it.folded; save(gs); renderGroups();
          if (backendOk) {
            api("/v1/workbench/groups/" + encodeURIComponent(g.id), {
              method: "PATCH", body: JSON.stringify({ folded: it.folded })
            });
          }
        }
      });
      wrap.appendChild(head);
      if (!g.folded) {
        var body = document.createElement("div"); body.className = "jt-group-body";
        var members = botsCache.filter(function (b) { return b.group_id === g.id; });
        body.textContent = members.length
          ? members.map(function (b) { return "· " + (b.name || b.id); }).join("\n")
          : "（空分组 — 右键分组可重命名 / 删除）";
        wrap.appendChild(body);
      }
      host.appendChild(wrap);
    });
  }
  function createGroup() {
    var name = window.prompt("新建分组 — 输入分组名", "新分组");
    if (name === null) return;
    name = (name || "").trim() || "新分组";
    if (backendOk) {
      api("/v1/workbench/groups", {
        method: "POST", body: JSON.stringify({ name: name })
      }).then(function (res) {
        if (res && res.group) {
          var gs = load(); gs.push(res.group); save(gs); renderGroups();
          toast("已新建分组「" + name + "」（已存后端）");
        } else { localCreate(); }
      });
    } else { localCreate(); }
    function localCreate() {
      var gs = load();
      gs.push({ id: "g" + Date.now().toString(36), name: name, folded: false });
      save(gs); renderGroups(); toast("已新建分组「" + name + "」");
    }
  }
  function renameGroup(id) {
    var gs = load(); var it = gs.find(function (x) { return x.id === id; }); if (!it) return;
    var name = window.prompt("重命名分组", it.name);
    if (name === null) return;
    it.name = (name || "").trim() || it.name; save(gs); renderGroups();
    if (backendOk) {
      api("/v1/workbench/groups/" + encodeURIComponent(id), {
        method: "PATCH", body: JSON.stringify({ name: it.name })
      });
    }
  }
  function deleteGroup(id) {
    save(load().filter(function (x) { return x.id !== id; }));
    botsCache.forEach(function (b) { if (b.group_id === id) b.group_id = ""; });
    renderGroups(); toast("分组已删除");
    if (backendOk) {
      api("/v1/workbench/groups/" + encodeURIComponent(id), { method: "DELETE" });
    }
  }
  function openMenu(x, y, items) {
    closeMenu();
    var m = document.createElement("div"); m.className = "jt-menu"; m.setAttribute("role", "menu");
    items.forEach(function (it) {
      var b = document.createElement("button"); b.type = "button";
      b.textContent = it.label; if (it.danger) b.className = "jt-danger";
      b.addEventListener("click", function () { closeMenu(); it.fn(); });
      m.appendChild(b);
    });
    document.body.appendChild(m);
    m.style.left = Math.min(x, window.innerWidth - 210) + "px";
    m.style.top = Math.min(y, window.innerHeight - items.length * 44 - 20) + "px";
  }
  function ensureGroups() {
    var scroll = document.querySelector(".wb-rail-scroll");
    if (!scroll) return;
    if (!document.getElementById("jt-hint")) {
      var hint = document.createElement("div"); hint.id = "jt-hint";
      hint.textContent = "右键此处 · 新建分组";
      scroll.appendChild(hint);
    }
    if (!document.getElementById("jt-groups")) {
      var host = document.createElement("div"); host.id = "jt-groups";
      scroll.appendChild(host);
    }
    renderGroups();
    var rail = document.querySelector(".wb-rail");
    if (rail && !rail.dataset.jtBound) {
      rail.dataset.jtBound = "1";
      rail.addEventListener("contextmenu", function (ev) {
        ev.preventDefault();
        var head = ev.target.closest ? ev.target.closest(".jt-group-head") : null;
        if (head) {
          var id = head.dataset.gid;
          openMenu(ev.clientX, ev.clientY, [
            { label: "新建分组", fn: createGroup },
            { label: "重命名分组", fn: function () { renameGroup(id); } },
            { label: "删除分组", danger: true, fn: function () { deleteGroup(id); } }
          ]);
        } else {
          openMenu(ev.clientX, ev.clientY, [
            { label: "新建分组", fn: createGroup },
            { label: "新建 Bot", fn: function () {
                /* P0-1 (Wave 2)：右键菜单真正触发原生创建——点原生新建按钮，
                   不再只弹 toast。按钮不在时才回落 toast。 */
                var btn = document.querySelector(".wb-new-bot-btn");
                if (btn) btn.click();
                else toast("未找到新建 Bot 按钮，请用左侧“+ 新建 Bot”。");
              } }
          ]);
        }
      });
    }
  }

  /* ================= v2: Boss hub ================= */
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
  /* 全部 · 23（27 项裁决后 22 项，机主走查 §4，2026-11-18 并入 V1.5；
     第三季 F2 再收口：主机命令白名单、安装自检（生产预检）为内部条目，
     已由后端注册表标 internal 并撤下机主面板，22 → 20；S3-1 面板定版批
     再对注册表：新增「今日小结」技能条目（深走 #36，原卡在经典主题被
     整栏隐藏的右栏里、面板无门），20 → 21；「系统状态与诊断」显示名
     收短为「系统状态」（深走 #34，target 锚点不变）：
     留 13 / 改名 3 / 合并 4 / 藏深 6 / 降级 1。label = 显示名（改名后），
     target = 壳侧栏原名（导航锚点，不许改）。合并去向：记提醒→提醒、
     我的员工→办公室、我的数据→数据与备份、通知中心→铃铛；藏深 5 项
     进「高级」折叠组，自改确认撤下清单（有提案时由聊天卡顶出，壳侧
     行为）；企业总览改名运行总览并降级到管理组。Fix-A（R4）：新增 首页
     （=工作台）与 用量与成本（→设置页用量锚点）；今日小结 面板显示名改
     为别名 晨间简报，目标文本仍为 今日小结；日常 8→9，全部 21→23。另有 4 个真机导航项
     早已合并（贾维斯=聊天本身、旧版操作台与操作台重复、全局总览并入
     企业总览、组织架构并入办公室）。 */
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

  var panel = null, panelFace = "daily", panelOpen = false;

  function bossName() {
    var n = document.querySelector(".os-user-name");
    return (n && n.textContent.trim()) || "Boss";
  }
  /* ============ owner numbers: real todo count + bell hygiene ======
     Single source of truth for every owner-visible count this overlay
     renders. todoCount comes from the F1 truth aggregate
     /v1/a2a/notifications counts.total (待确认提醒 + 待批审批 +
     未确认通知，后端现算的唯一聚合面); when counts is absent
     (older gateway during rolling upgrade) it falls back to
     /v1/approvals/summary's pending. auditDev is 1 while /v1/ready
     reports the audit evidence chain as unverified/broken — the
     shell turns that into a bell item, which this overlay filters
     back out (see header note).
     Published as window.JARVIS_TODO for jarvis-future-theme.js. */
  var JARVIS_TODO = { count: null, auditDev: 0 };
  window.JARVIS_TODO = JARVIS_TODO;
  function pollTodoCount() {
    api("/v1/a2a/notifications").then(function (d) {
      if (d && d.counts && typeof d.counts.total === "number") {
        JARVIS_TODO.count = d.counts.total;
        syncBadges();
        return;
      }
      /* counts 缺失时回退旧口径（滚动兼容）：待办审批页的 summary。 */
      api("/v1/approvals/summary").then(function (s) {
        if (s && typeof s.pending === "number") {
          JARVIS_TODO.count = s.pending;
          syncBadges();
        }
      });
    });
  }
  function pollAuditDev() {
    api("/v1/ready").then(function (d) {
      var es = d && d.checks && d.checks.audit_store &&
               d.checks.audit_store.evidence_status;
      JARVIS_TODO.auditDev = (es === "unverified" || es === "broken") ? 1 : 0;
      fixBell();
    });
  }
  /* Bell badge: React writes the raw synthesized-item count; whenever
     it changes we re-apply raw-minus-dev so the visible number only
     counts owner-facing items. bellShown guards against our own
     writes being mistaken for a new raw value. */
  var bellRaw = null, bellShown = null;
  function fixBell() {
    var b = document.querySelector(".os-icon-btn-badge");
    if (!b) { bellRaw = null; bellShown = null; fixBellPanel(); return; }
    var cur = parseInt(b.textContent.trim(), 10);
    if (isNaN(cur)) return;
    if (cur !== bellShown) bellRaw = cur;
    var want = Math.max(0, (bellRaw || 0) - JARVIS_TODO.auditDev);
    if (want <= 0) {
      b.style.display = "none";
      bellShown = 0;
    } else {
      b.style.display = "";
      if (cur !== want) b.textContent = String(want);
      bellShown = want;
    }
    var btn = b.closest ? b.closest("button") : null;
    if (btn) btn.setAttribute("aria-label", "通知，" + want + " 条");
    fixBellPanel();
  }
  function fixBellPanel() {
    var panel = document.getElementById("os-notifications-panel");
    if (!panel) return;
    /* hide the developer-class audit item: from its title leaf, climb
       to the item container (the first ancestor that also carries the
       detail text, which mentions "checkpoint" in both variants) */
    panel.querySelectorAll("*").forEach(function (el) {
      if (el.children.length) return;
      var tx = (el.textContent || "").trim();
      if (tx.indexOf("审计证据链") !== 0) return;
      var item = el;
      for (var up = 0; up < 5 && item.parentElement && item.parentElement !== panel; up++) {
        item = item.parentElement;
        if ((item.textContent || "").indexOf("checkpoint") >= 0) break;
      }
      if (item !== panel) {
        item.style.display = "none";
        item.dataset.jfDevHidden = "1";
      }
    });
    /* header count: a leaf element whose whole text is the raw count
       (badge/count class, or one we already corrected) becomes the
       corrected count */
    if (bellRaw !== null) {
      var want = Math.max(0, bellRaw - JARVIS_TODO.auditDev);
      panel.querySelectorAll("*").forEach(function (el) {
        if (el.children.length) return;
        if ((el.textContent || "").trim() !== String(bellRaw)) return;
        var cls = (el.className && el.className.indexOf) ? el.className : "";
        if (cls.indexOf("badge") >= 0 || cls.indexOf("count") >= 0 || el.dataset.jfCount === "1") {
          el.textContent = String(want);
          el.dataset.jfCount = "1";
        }
      });
    }
  }
  /* Page-title fallback repair (allowlist) + 企业总览→运行总览 rename
     (walkthrough §4 verdict; the enterprise page keeps its own sub). */
  function fixPageTitle() {
    /* the workbench page sub is design-speak （窄左栏、Bot 单聊…), not
       owner copy — hide it */
    document.querySelectorAll(".os-page-title, h1").forEach(function (el) {
      if ((el.textContent || "").trim() === "工作台") {
        var head = el.closest(".os-page-head") || el.parentElement;
        var sub = head && head.querySelector(".os-page-sub");
        if (sub) sub.style.display = "none";
      }
    });
    var t = null;
    document.querySelectorAll(".os-page-title, h1").forEach(function (el) {
      if (!t && (el.textContent || "").trim() === "企业总览") t = el;
    });
    if (!t) return;
    var onAllow = false;
    document.querySelectorAll("h1, h2, h3, .os-card-title").forEach(function (c) {
      if ((c.textContent || "").trim() === "主机命令白名单") onAllow = true;
    });
    if (onAllow) {
      t.textContent = "主机命令白名单";
      var sub = document.querySelector(".os-page-head .os-page-sub");
      if (sub) sub.textContent = "贾维斯能直接跑哪些主机命令（机主专属）";
    } else {
      t.textContent = "运行总览";
    }
  }
  /* W1 (cont.): the enterprise page prints a raw API line
     (GET /v1/org/tree 返回 0 个节点) — not owner copy. The cards
     render after the title, so this sweep keys off the RENAMED title
     and runs on every tick while the page is open. */
  function fixEnterpriseApiLine() {
    var onPage = false;
    document.querySelectorAll(".os-page-title, h1").forEach(function (el) {
      if ((el.textContent || "").trim() === "运行总览") onPage = true;
    });
    if (!onPage) return;
    document.querySelectorAll("span, div, p, code").forEach(function (el) {
      if (el.children.length) return;
      if ((el.textContent || "").indexOf("/v1/org/tree") >= 0) {
        el.style.display = "none";
      }
    });
  }

  /* ============ V1.5: login declutter (L-01) + topbar slimming (T-01)
     + copy swaps (spec cards' visible-copy lists) ================== */
  function fixLogin() {
    var login = document.querySelector(".os-login");
    if (!login) return;
    var sub = login.querySelector("p.os-login-sub");
    if (sub && sub.textContent.indexOf("全栈") >= 0) {
      sub.textContent = "你的 AI 工作台，随身带着走。";
    }
    /* first-run wizard (§1-2/§1-3): the aside opens with a warning —
       swap in the welcome line; the step-1 explanation drops the
       管理范围 jargon for the spec card's plain copy */
    login.querySelectorAll("p.os-login-sub").forEach(function (p) {
      if (p.textContent.indexOf("管理范围") >= 0) {
        p.textContent = "这台机器还没有账号。先创建你的账号，创建好会给你一份恢复材料，请收好。";
      }
    });
    var note = login.querySelector(".os-login-aside-note");
    if (note && note.textContent.indexOf("任何人都无法登录") >= 0) {
      note.textContent = "我是贾维斯，查资料、写东西、记个事、建个 Bot，一句话就行。先花一分钟把这台机器设置好。";
      note.classList.add("jt-note-welcome");
    }
    login.querySelectorAll(".os-login-aside-mark, .os-login-mark").forEach(function (mark) {
      if (mark.querySelector("img.jt-login-mascot")) return;
      var img = document.createElement("img");
      img.className = "jt-login-mascot";
      img.src = "/jarvis-soft-companion-icon.png";
      img.alt = "JARVIS 吉祥物";
      mark.appendChild(img);
    });
    /* S3-5 naming sweep: the dist login foot's consent line still
       carries the implementation note 「…权限判断始终在服务端完成。」
       (login spec card §5 bans implementation notes there, and gives
       the simplified consent line). The sentence lives in the dist
       bundle itself, so the overlay rewrites the foot's text node;
       the English form is matched too, because the i18n overlay may
       have translated the node before this tick runs. The simplified
       line is in the i18n dictionary, so English mode re-translates
       it on the next i18n tick. */
    var footConsent = login.querySelector(".os-login-foot");
    if (footConsent) {
      for (var ci = 0; ci < footConsent.childNodes.length; ci++) {
        var cnode = footConsent.childNodes[ci];
        if (cnode.nodeType !== 3) continue;
        var ctext = cnode.textContent || "";
        if (ctext.indexOf("权限判断始终在服务端") >= 0 ||
            ctext.indexOf("permission checks always happen on the server") >= 0) {
          cnode.textContent = "登录即代表同意以同一账号在各端使用。";
        }
      }
    }
    /* L-01 勘误补修（0.5.1 干净室验包发现）：内部统计（已登记账号 N ·
       可登录 N · 会话有效期 N 小时）除了侧栏 .os-login-status 块之外，
       还以裸文本形式重复渲染在 .os-login-foot 里（同意句后 <br> 跟随的
       文本节点，无类名可挂 CSS）。原验收只验了状态块、漏了页脚这份。
       修法：不动节点结构（React 持有这些节点），把统计段的文本节点
       逐个清空、<br> 隐藏——最终渲染里这行字不出现。向导页与登录页
       共用同一 .os-login 外壳，一处修两处。 */
    var foot = login.querySelector(".os-login-foot");
    if (foot && foot.textContent.indexOf("已登记账号") >= 0) {
      var lastBr = null;
      var inStats = false;
      for (var fi = 0; fi < foot.childNodes.length; fi++) {
        var node = foot.childNodes[fi];
        if (!inStats && node.nodeType === 1 && node.tagName === "BR") lastBr = node;
        if (node.nodeType === 3 && node.textContent.indexOf("已登记账号") >= 0) {
          inStats = true;
        }
        if (inStats) {
          if (node.nodeType === 3) node.textContent = "";
          else if (node.nodeType === 1) node.style.display = "none";
        }
      }
      if (inStats && lastBr) lastBr.style.display = "none";
    }
  }
  /* ============ F7: wizard gate loop repair (deep #32 / #40) ========
     The shell's bootstrap gate classifies the client by viewport width
     (St(): innerWidth < 768 -> "mobile") and, on a fresh instance
     (root_account_exists === false), renders only the remote guide
     instead of the create-account form. The guide's "recheck" button
     switches unconditionally back to the login page, whose
     「首次使用，创建本机账号」 link switches back to bootstrap — on a
     narrow window the two pages bounce forever and the form never
     appears, even when the backend says this client IS local
     (recovery.local === true) and would accept the registration.
     The dist bundle is canonical and must not be patched, so this
     overlay breaks the loop at the two bounce points, ONLY while no
     root account exists:
       - login page: hide the create link (it can only bounce) and put
         an actionable hint in its place;
       - guide page (local clients only): append the same way-out hint
         so the guide becomes a terminal state, not a bounce node.
     Widening the window to >= 768px undoes everything and hands the
     flow back to the shell's native rendering. All injected nodes
     carry data-jt-wizard-hint markers, so the observer's repeated
     calls are idempotent. */
  var WIZARD_HINT_LOCAL = "初始化表单在窄窗口下会被收起：把窗口拉宽到 768px 以上后刷新本页，即可在此创建账号；也可以在桌面端完成初始化。";
  var WIZARD_HINT_REMOTE = "首次初始化需在这台电脑的桌面端完成，完成后回此页登录。";
  var wizardConfigPromise = null;
  function wizardConfig() {
    if (!wizardConfigPromise) {
      wizardConfigPromise = fetch("/v1/auth/config", { credentials: "same-origin" })
        .then(function (r) { return r && r.ok ? r.json() : null; })
        .catch(function () { return null; });
    }
    return wizardConfigPromise;
  }
  function wizardMakeHint(kind, text) {
    var hint = document.createElement("p");
    hint.setAttribute("data-jt-wizard-hint", kind);
    hint.className = "jt-wizard-hint";
    hint.setAttribute("style",
      "font-size:13px;line-height:1.7;margin:10px 0;padding:10px 12px;" +
      "border-radius:10px;border:1px solid rgba(200,130,60,.55);" +
      "background:rgba(200,130,60,.12)");
    hint.textContent = text;
    return hint;
  }
  function wizardUndo() {
    document.querySelectorAll("[data-jt-wizard-hint]").forEach(function (n) {
      if (n.parentNode) n.parentNode.removeChild(n);
    });
    document.querySelectorAll("[data-jt-wizard-hidden]").forEach(function (el) {
      el.style.display = "";
      el.removeAttribute("data-jt-wizard-hidden");
    });
  }
  function fixWizardGate() {
    if (window.innerWidth >= 768) { wizardUndo(); return; }
    wizardConfig().then(function (cfg) {
      /* Only the fresh-initialization state is ours to touch; once a
         root exists (incl. open multi-account registration) the shell
         flow is left completely alone. Re-check width/root at apply
         time: the fetch may resolve after a resize or a registration. */
      if (!cfg || cfg.root_account_exists !== false) { wizardUndo(); return; }
      if (window.innerWidth >= 768) { wizardUndo(); return; }
      var local = !!(cfg.recovery && cfg.recovery.local === true);
      var text = local ? WIZARD_HINT_LOCAL : WIZARD_HINT_REMOTE;
      /* login side: the create link can only bounce back to the guide */
      document.querySelectorAll("button, a").forEach(function (el) {
        if ((el.textContent || "").trim() !== "首次使用，创建本机账号") return;
        if (el.getAttribute("data-jt-wizard-hidden") === "1") return;
        el.setAttribute("data-jt-wizard-hidden", "1");
        el.style.display = "none";
        if (!document.querySelector('[data-jt-wizard-hint="login"]') && el.parentNode) {
          el.parentNode.insertBefore(wizardMakeHint("login", text), el.nextSibling);
        }
      });
      /* guide side: give the remote guide a way out (local clients) */
      var guide = document.querySelector('[data-testid="bootstrap-remote-guide"]');
      if (guide && local && !guide.querySelector('[data-jt-wizard-hint="guide"]')) {
        guide.appendChild(wizardMakeHint("guide", WIZARD_HINT_LOCAL));
      }
    });
  }
  function fixTopbar() {
    document.querySelectorAll(".os-topbar span, header span").forEach(function (sp) {
      if ((sp.textContent || "").trim() === "下载桌面版") {
        var btn = sp.closest("button, a");
        if (btn) btn.style.display = "none";
      }
    });
  }
  var TEXT_SWAPS = [
    ["记一句", "存下来"]
  ];
  function fixTextSwaps() {
    document.querySelectorAll("button, a").forEach(function (el) {
      if (el.children.length) return;
      var tx = (el.textContent || "").trim();
      for (var i = 0; i < TEXT_SWAPS.length; i++) {
        if (tx === TEXT_SWAPS[i][0]) el.textContent = TEXT_SWAPS[i][1];
      }
    });
    /* W10: 「Key 归属 · jarvis2 次」缺分隔符 → 「jarvis · 2 次」 */
    document.querySelectorAll("span, div, td, li, p").forEach(function (el) {
      if (el.children.length) return;
      var tx = el.textContent || "";
      if (tx.indexOf("Key 归属") < 0) return;
      var fixed = tx.replace(/(Key 归属\s*·\s*)([A-Za-z][A-Za-z0-9_-]*?)(\d+)(\s*次)/, "$1$2 · $3$4");
      if (fixed !== tx) el.textContent = fixed;
    });
  }

  /* ============ S3 F2: entry dedup + jargon sweep (fallback net) ====
     The backend entry registry is the source of truth: internal
     entries carry internal=true and the owner view
     filters them. The shell (dist) still renders its own sidebar and
     settings directory, so this sweep is the net for whatever leaks:
       - hide internal/jargon doors in shell chrome (sidebar, bottom
         nav, settings directory): 主机命令白名单 / 生产预检 / 自改确认
       - hide merged-away second doors: 通知中心 (→ bell), 旧版操作台
         (→ 操作台). (账号与成员 / 系统与诊断 turned out to be settings
         directory GROUP headers, not doors — the only doors under them
         are 我的账号与安全 / 系统状态与诊断, so they stay.)
       - #33: the overlay-created mobile brand button is labelled
         贾维斯工作台 (unified name, S3-5 direction) instead of a bare
         贾维斯 that read as a door into the 工作台 view; the nav doors
         named 贾维斯 land on the 贾维斯 page and keep their name
       - standalone English "Owner" labels read 机主
     Only leaf, clickable chrome elements are touched; page titles and
     body copy are left alone, and panel nav anchors (.os-nav-item
     targets used by navTo) keep their original names. */
  var F2_HIDE = ["主机命令白名单", "生产预检", "自改确认", "通知中心",
                 "旧版操作台"];
  function f2LeafText(el) {
    if (el.children && el.children.length) return null;
    return (el.textContent || "").trim();
  }
  /* nav/directory doors carry icon children, so match on the door's
     whole trimmed text and relabel through its label leaf */
  function f2LabelLeaf(el, label) {
    if (f2LeafText(el) === label) return el;
    var leaves = el.querySelectorAll("span, div, a, button");
    for (var i = 0; i < leaves.length; i++) {
      if (f2LeafText(leaves[i]) === label) return leaves[i];
    }
    return null;
  }
  function fixEntryDedup() {
    document.querySelectorAll(".os-nav-item, .os-bottom-item").forEach(function (el) {
      var tx = (el.textContent || "").trim();
      if (F2_HIDE.indexOf(tx) >= 0) { el.style.display = "none"; return; }
      /* NOTE: the 贾维斯 nav doors are NOT relabelled — live probing
         (upgrade3-evidence/f2) shows they land on the page titled
         贾维斯 (butler), so name and landing already agree there.
         The deep-walk #33 landing (工作台) traces to in-view brand /
         Bot-name elements, not to these doors; see writeoff D1. */
    });
    document.querySelectorAll(
      ".os-sidebar button, .os-sidebar a, nav button, nav a"
    ).forEach(function (el) {
      if (el.classList.contains("os-nav-item")) return;
      var tx = f2LeafText(el);
      if (tx === null) return;
      if (F2_HIDE.indexOf(tx) >= 0) {
        (el.closest("li") || el).style.display = "none";
      }
    });
    /* settings directory: items are plain buttons/links in the page
       body (not .os-nav-item, so panel nav anchors are unaffected) */
    var title = document.querySelector(".os-page-title");
    if (title && title.textContent.trim() === "系统设置") {
      document.querySelectorAll("button, a, li").forEach(function (el) {
        if (el.classList.contains("os-nav-item")) return;
        var tx = (el.textContent || "").trim();
        if (F2_HIDE.indexOf(tx) >= 0) {
          (el.closest("li") || el).style.display = "none";
        } else if (tx === "审批签发") {
          var leaf = f2LabelLeaf(el, "审批签发");
          if (leaf) leaf.textContent = "审批授权";
        }
      });
      /* the word Owner inside settings copy reads 机主 in owner view */
      document.querySelectorAll("span, div, p, li, td").forEach(function (el) {
        var tx = f2LeafText(el);
        if (tx && tx.indexOf("Owner") >= 0) {
          el.textContent = tx.replace(/Owner/g, "机主");
        }
      });
    }
    /* English jargon: a standalone "Owner" role label reads 机主 */
    document.querySelectorAll("span, div, td, li, button, a").forEach(function (el) {
      if (f2LeafText(el) === "Owner") el.textContent = "机主";
    });
  }

  /* ============ V1.5 batch 2: chat / settings / capability / account == */
  function lastUserQuestion() {
    var rows = document.querySelectorAll(".wb-msg-user");
    if (!rows.length) return "";
    var row = rows[rows.length - 1];
    var body = row.querySelector(".wb-msg-body, .wb-msg-text, .wb-msg-content") || row;
    var tx = (body.textContent || "").trim();
    /* strip the action-bar labels + timestamp glued onto the row text */
    ["引用", "撤回", "编辑", "☆ 收藏", "复制", "存下来", "记一句"].forEach(function (w) {
      tx = tx.replace(new RegExp(w + "$"), "").trim();
    });
    tx = tx.replace(/\d{1,2}:\d{2}(:\d{2})?$/, "").trim();
    return tx.slice(0, 500);
  }
  /* W5: no-Key notice rows get a direct 去填 Key entry; the question is
     stashed and prefilled back into the composer afterwards, so the
     owner never retypes it. §2-3: voice/mic system rows render as
     light inline notes, not chat bubbles. */
  /* S3-1 DEG (#10 root cause, measured 2026-11-22): the W5 matcher only
     recognised the two MockProvider no-Key strings — 2 of the 20
     inventoried degradation texts that mention Key/config. Every other
     such text (generation failure, invalid/revoked Key, quota
     exhausted, all-models-failed chain, shell-chat Ya/Xa errors) fell
     through, and the shell chat renders its errors as .chat-error
     inside .chat-bubble, never as .wb-msg, so that whole surface was
     unscanned. The matcher below is the degradation inventory itself:
     any assistant/system degradation text that mentions Key, quota or
     model configuration gets the entry. The canonical list lives in
     tests/test_s3_deg_key_entry.py — keep both in step. */
  var JT_KEY_DEGRADE_RE = /模型与\s*Key|我的\s*Key|模型密钥|配置模型|未配置|没有配置模型|还没有[^。；\n]{0,12}Key|API Key|密钥[^。；\n]{0,6}(无效|失效|更新|重新|吊销|停用)|Key[^。；\n]{0,6}(无效|失效|已被吊销|已被停用|吊销|停用)|额度[^。；\n]{0,8}(不足|已用完|用完|耗尽|已耗尽)|余额不足|充值|调高上限|换一个还有额度的|换用有额度的|No model is configured|No model configured/i;
  /* Land on the real fill-Key face, not just the settings page: the
     settings view defaults to the 模型与 Key tab, but if it is already
     open on another tab the sidebar click alone lands elsewhere.
     Poll for the tab, activate it, then scroll the 模型与 Key card
     (#settings-models, the ModelManager face) into view. */
  function focusKeyFace() {
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      var card = document.getElementById("settings-models");
      if (card) {
        card.scrollIntoView({ behavior: "smooth", block: "start" });
        clearInterval(iv);
        return;
      }
      var tab = null;
      document.querySelectorAll("button.mp-tab, [role='tab']").forEach(function (b) {
        if ((b.textContent || "").trim() === "模型与 Key") tab = b;
      });
      if (tab && tab.getAttribute("aria-selected") !== "true") tab.click();
      if (tries > 25) clearInterval(iv); /* ~5s */
    }, 200);
  }
  function gotoKeyFace(anchorBtn) {
    var q = lastUserQuestion();
    if (q) { try { sessionStorage.setItem("jt.pendingQuestion", q); } catch (e) {} }
    if (document.getElementById("settings-models") ||
        document.querySelector(".mp-tabs")) {
      focusKeyFace();
      return;
    }
    navTo("系统设置", anchorBtn, function (ok) { if (ok) focusKeyFace(); });
  }
  function makeKeyCta() {
    var btn = document.createElement("button");
    btn.type = "button"; btn.className = "jt-key-cta"; btn.textContent = "去填 Key";
    btn.addEventListener("click", function () { gotoKeyFace(btn); });
    return btn;
  }
  function fixChatKey() {
    document.querySelectorAll(".wb-msg").forEach(function (row) {
      var tx = row.textContent || "";
      if (/麦克风|录音权限|语音输入/.test(tx) && !row.classList.contains("wb-msg-user")) {
        row.classList.add("jt-inline-note");
      }
      if (row.dataset.jtKey || row.classList.contains("wb-msg-user")) return;
      if (!JT_KEY_DEGRADE_RE.test(tx)) return;
      row.dataset.jtKey = "1";
      row.appendChild(makeKeyCta());
    });
    /* Shell chat surface: errors render as .chat-error (not .wb-msg).
       The budget error carries the shell's own configure/usage action
       buttons — when any native button is already present, do not add
       a duplicate entry. The pre-chat .chat-model-banner likewise has
       its own 去配置模型 button and is not scanned here. */
    document.querySelectorAll(".chat-error").forEach(function (box) {
      if (box.dataset.jtKey) return;
      if (box.querySelector("button")) { box.dataset.jtKey = "native"; return; }
      if ((box.textContent || "").indexOf("本次调用会超出当前额度") >= 0) return;
      if (!JT_KEY_DEGRADE_RE.test(box.textContent || "")) return;
      box.dataset.jtKey = "1";
      box.appendChild(makeKeyCta());
    });
    var pq = sessionStorage.getItem("jt.pendingQuestion");
    if (pq && document.querySelector(".wb-chat")) {
      var ta = document.querySelector(".wb-composer textarea");
      if (ta && !ta.value) {
        sessionStorage.removeItem("jt.pendingQuestion");
        fillComposer(pq);
      }
    }
  }
  /* W6/W7: settings — hide the unverified aggregator preset chip, the
     timeout field loses 必填 and gains a visible default, pip-install
     instructions never reach the owner (package users get the human
     line instead). */
  function fixSettings() {
    var title = document.querySelector(".os-page-title");
    if (!title || title.textContent.trim() !== "系统设置") return;
    document.querySelectorAll("button").forEach(function (b) {
      if ((b.textContent || "").indexOf("杰夫") >= 0) b.style.display = "none";
    });
    document.querySelectorAll("label, span, div").forEach(function (el) {
      if (el.children.length) return;
      var tx = (el.textContent || "").trim();
      if (tx === "超时（秒，必填）") {
        el.textContent = "超时（秒）";
        var row = el.closest("div, li, tr") || el.parentElement;
        var input = row && row.querySelector("input");
        if (input && !input.value && !input.dataset.jtDefaulted) {
          input.dataset.jtDefaulted = "1";
          var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
          setter.call(input, "120");
          input.dispatchEvent(new Event("input", { bubbles: true }));
          input.dispatchEvent(new Event("change", { bubbles: true }));
        }
      }
      if (tx.indexOf("pip install") >= 0) {
        el.textContent = tx.replace(/pip install[^\s，。；]*/g, "安装包自带组件");
      }
    });
  }
  /* W8/W9: capability centre — the long 说明 folds to one line, the
     empty state grows a real first-skill entry, tool tiers speak human
     and source file paths leave the table. */
  function fixCapability() {
    var title = document.querySelector(".os-page-title");
    if (!title || title.textContent.trim() !== "能力中心") return;
    document.querySelectorAll("*").forEach(function (el) {
      if (el.children.length) return;
      var tx = (el.textContent || "").trim();
      if (/^src\/[\w./]+\.py:\w+$/.test(tx)) {
        el.style.display = "none";
        if (el.parentElement) el.parentElement.title = tx;
        return;
      }
      if (/^[ABC] 档 · /.test(tx)) { el.textContent = tx.replace(/^[ABC] 档 · /, ""); return; }
      if (tx === "C 档") { el.textContent = "能操控电脑"; return; }
      if (tx.indexOf("C 档（操控电脑 / 看屏幕）") >= 0) {
        el.textContent = tx.replace("C 档（操控电脑 / 看屏幕）", "能操控电脑的工具");
      }
    });
    /* 说明 fold */
    document.querySelectorAll("h1, h2, h3, h4, div, span").forEach(function (h) {
      if ((h.textContent || "").trim() !== "说明" || h.dataset.jtFoldBound) return;
      var card = h.parentElement;
      if (!card || card.dataset.jtFolded) return;
      card.dataset.jtFolded = "1"; h.dataset.jtFoldBound = "1";
      var bodyEls = Array.from(card.children).filter(function (c) { return c !== h; });
      bodyEls.forEach(function (c) { c.style.display = "none"; });
      h.classList.add("jt-fold-toggle");
      h.textContent = "说明 · 点开看";
      h.addEventListener("click", function () {
        var open = bodyEls.length && bodyEls[0].style.display !== "none";
        bodyEls.forEach(function (c) { c.style.display = open ? "none" : ""; });
        h.textContent = open ? "说明 · 点开看" : "说明 · 收起";
      });
    });
    /* empty-state first-skill entry: attach to the SMALLEST matching
       box only (the empty-state card itself, not its ancestors) */
    var candidates = Array.from(document.querySelectorAll("div, section"))
      .filter(function (box) { return (box.textContent || "").includes("还没有技能"); });
    if (candidates.length && !document.querySelector(".jt-big-cta")) {
      var box = candidates.reduce(function (a, b) {
        return (a.textContent.length <= b.textContent.length) ? a : b;
      });
      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "jt-big-cta"; btn.textContent = "装第一个技能";
      btn.addEventListener("click", function () {
        var nb = Array.from(document.querySelectorAll("button"))
          .find(function (b) { return (b.textContent || "").trim() === "新建技能" && b.offsetParent !== null; });
        if (nb) nb.click();
        else toast("到右侧「新建技能」就能装第一个技能");
      });
      box.appendChild(btn);
    }
  }
  /* W4: the post-logout notice is a normal state, not an error — the
     shell renders it with the red .os-alert skin; re-skin just that
     notice (real error alerts keep the red). */
  function fixAlerts() {
    document.querySelectorAll(".os-alert").forEach(function (el) {
      if ((el.textContent || "").indexOf("你已退出登录") >= 0) {
        el.classList.add("jt-alert-neutral");
      }
    });
  }
  /* §5-8: the account & security page carries a resident plain-language
     recovery-code explanation. */
  function fixAccount() {
    var title = document.querySelector(".os-page-title");
    if (!title || title.textContent.trim() !== "我的账号与安全") return;
    if (document.getElementById("jt-recovery-card")) return;
    var host = title.closest(".os-page") || title.parentElement;
    if (!host) return;
    var card = document.createElement("div");
    card.id = "jt-recovery-card"; card.className = "jt-recovery-card";
    card.innerHTML = "<h3>恢复码是什么</h3><p>恢复码是你忘了密码时把账号找回来的唯一凭证，" +
      "创建账号时只显示一次。请把它抄在纸上，或存进手机备忘录收好；不要截图发微信——" +
      "截图会同步到云端，别人拿到就能找回你的账号。</p>";
    host.appendChild(card);
  }
  /* V4 补：设置卡口径「关于承接下载桌面版」——顶栏下载钮已在 V1.5 减肥
     移除，下载入口落到「关于与隐私」页（设置分组地图的关于区）：常驻一行
     文字链，指向与登录页下载链同一地址（仓库 GitHub Releases 最新版）。 */
  function fixAbout() {
    var title = document.querySelector(".os-page-title");
    if (!title || title.textContent.trim() !== "关于与隐私") return;
    if (document.getElementById("jt-about-download")) return;
    var host = title.closest(".os-page") || title.parentElement;
    if (!host) return;
    var card = document.createElement("div");
    card.id = "jt-about-download"; card.className = "jt-recovery-card";
    card.innerHTML = "<h3>在其他电脑上用贾维斯</h3><p>这台机器上已经装好了。" +
      "想在另一台 Windows 电脑上用，下载桌面版安装即可，账号与数据用备份迁移带过去。</p>" +
      "<p><a href=\"https://github.com/yhd952700-prog/YHD/releases/latest\" target=\"_blank\" " +
      "rel=\"noopener noreferrer\" style=\"text-decoration: underline;\">下载 Windows 桌面版</a></p>";
    host.appendChild(card);
  }
  /* §1-7: on the one-time recovery display, the keep-it-safe guidance
     sits with the material and 下载恢复材料 comes before 我已保存. */
  function fixRecoveryDialog() {
    var save = Array.from(document.querySelectorAll("button"))
      .find(function (b) { return (b.textContent || "").trim() === "我已保存" && b.offsetParent !== null; });
    if (!save) return;
    var box = save.parentElement;
    for (var i = 0; i < 4 && box; i++) {
      if ((box.textContent || "").indexOf("恢复") >= 0) break;
      box = box.parentElement;
    }
    if (!box || box.dataset.jtRecoveryTip) return;
    box.dataset.jtRecoveryTip = "1";
    var dl = Array.from(box.querySelectorAll("button, a"))
      .find(function (b) { return (b.textContent || "").indexOf("下载恢复材料") >= 0; });
    if (dl && save.parentElement === dl.parentElement) {
      dl.parentElement.insertBefore(dl, save);
    }
    var tip = document.createElement("p");
    tip.className = "jt-recovery-tip";
    tip.textContent = "请把恢复材料抄在纸上或存进手机备忘录收好，不要截图发微信。";
    box.appendChild(tip);
  }

  /* ============ V1.5 batch 3: mobile (M-01, spec card 手机端) =======
     ≤480px: slim topbar (小铁 + 贾维斯 + bell), Bot rail becomes a
     drawer (brand tap opens, shade / pick closes), bottom nav
     converges to 贾维斯 / 任务 / 空间 / 设置, long-press on the rail
     replaces right-click. Desktop layout is untouched. */
  function syncMobileMode() {
    var m = window.matchMedia("(max-width: 480px)").matches;
    document.body.classList.toggle("jt-mobile", m);
    if (m) {
      var topbar = document.querySelector(".os-topbar");
      if (topbar) {
        Array.from(topbar.children).forEach(function (ch) {
          var keep = ch.id === "jt-mobile-brand" ||
            (ch.querySelector && (ch.querySelector(".jt-keep") || ch.classList.contains("jt-keep")));
          ch.classList.toggle("jt-m-keep", !!keep);
        });
      }
    }
    syncMobileHint();
  }
  function syncMobileHint() {
    var hint = document.getElementById("jt-hint");
    if (!hint) return;
    /* F3: this line is rewritten on every tick, so it must speak the
       active UI language itself — the i18n overlay cannot win a
       rewrite race against an unconditional setter. */
    var en = window.JARVIS_LANG === "en";
    hint.textContent = window.matchMedia("(max-width: 480px)").matches
      ? (en ? "Long-press to create a group" : "长按新建分组")
      : (en ? "Right-click here · New group" : "右键此处 · 新建分组");
  }
  function ensureMobile() {
    var topbar = document.querySelector(".os-topbar");
    if (topbar && !document.getElementById("jt-mobile-brand")) {
      var brand = document.createElement("button");
      brand.type = "button"; brand.id = "jt-mobile-brand"; brand.className = "jt-mobile-brand";
      brand.innerHTML = '<img src="/jarvis-soft-companion-icon.png" alt="JARVIS 吉祥物"><span>贾维斯工作台</span>';
      brand.addEventListener("click", function () {
        document.body.classList.toggle("jt-drawer-open");
      });
      topbar.insertBefore(brand, topbar.firstChild);
    }
    document.querySelectorAll(".os-topbar .os-icon-btn").forEach(function (b) {
      if ((b.getAttribute("aria-label") || "").indexOf("通知") === 0) {
        b.classList.add("jt-keep");
        /* the bell sits inside an unnamed wrapper in the actions
           cluster — keep its ancestors too, or the cluster slimming
           hides the wrapper and the bell with it */
        var p = b.parentElement;
        while (p && !p.classList.contains("os-topbar")) {
          p.classList.add("jt-keep");
          if (p.classList.contains("os-topbar-actions")) break;
          p = p.parentElement;
        }
      }
    });
    if (!document.getElementById("jt-shade")) {
      var shade = document.createElement("div"); shade.id = "jt-shade";
      shade.addEventListener("click", function () {
        document.body.classList.remove("jt-drawer-open");
      });
      document.body.appendChild(shade);
    }
    var nav = document.querySelector(".os-bottom-nav");
    if (nav && !nav.dataset.jtMobile) {
      nav.dataset.jtMobile = "1";
      var hideLabels = ["企业总览", "办公室", "知识", "能力中心"];
      var taskItem = null, settingsItem = null;
      Array.from(nav.children).forEach(function (item) {
        var tx = (item.textContent || "").trim();
        if (hideLabels.indexOf(tx) >= 0) item.classList.add("jt-nav-hide");
        if (tx === "任务") taskItem = item;
        if (tx === "设置") settingsItem = item;
      });
      if (taskItem && !taskItem.querySelector(".jt-boss-badge")) {
        var bd = document.createElement("span");
        bd.className = "jt-boss-badge jt-nav-badge";
        taskItem.appendChild(bd);
        syncBadges();
      }
      var space = document.createElement(settingsItem ? settingsItem.tagName : "button");
      space.className = (settingsItem ? settingsItem.className : "") + " jt-nav-space";
      space.textContent = "空间";
      space.addEventListener("click", function (ev) {
        /* stop the document-level "click outside closes the panel"
           handler from instantly re-closing what this tap opens */
        ev.stopPropagation();
        var tab = document.getElementById("jf-tab-space");
        if (document.body.classList.contains("jf-on") && tab) {
          document.body.classList.add("jf-space-open");
          tab.click();
        } else {
          openPanel();
          fixMobilePanel();
        }
      });
      if (settingsItem) nav.insertBefore(space, settingsItem); else nav.appendChild(space);
      document.addEventListener("click", function (ev) {
        if (ev.target.closest && ev.target.closest(".jf-space-item")) {
          document.body.classList.remove("jf-space-open");
        }
      });
    }
    var rail = document.querySelector(".wb-rail");
    if (rail && !rail.dataset.jtMobileBound) {
      rail.dataset.jtMobileBound = "1";
      rail.addEventListener("click", function (ev) {
        if (ev.target.closest && ev.target.closest(".wb-bot, .wb-bots button")) {
          document.body.classList.remove("jt-drawer-open");
        }
      });
      var lpTimer = null, lpX = 0, lpY = 0;
      rail.addEventListener("touchstart", function (ev) {
        if (!window.matchMedia("(max-width: 480px)").matches) return;
        if (ev.target.closest && ev.target.closest("button, .wb-bot, input, textarea, a")) return;
        var t = ev.touches[0]; lpX = t.clientX; lpY = t.clientY;
        lpTimer = setTimeout(function () {
          rail.dispatchEvent(new MouseEvent("contextmenu", {
            bubbles: true, cancelable: true, clientX: lpX, clientY: lpY
          }));
        }, 550);
      }, { passive: true });
      ["touchend", "touchmove", "touchcancel"].forEach(function (evt) {
        rail.addEventListener(evt, function () {
          if (lpTimer) { clearTimeout(lpTimer); lpTimer = null; }
        }, { passive: true });
      });
    }
    syncMobileMode();
  }

  /* On phones the shell drops the future theme's right glass screen
     (no .wb-right, no jf space), so the hub panel is the space UI in
     the future theme too — but jarvis-future-theme.css force-hides it
     with !important (desktop design). Mirror panelOpen into the
     inline display so the panel can open on mobile jf. */
  function fixMobilePanel() {
    if (!panel) return;
    if (!document.body.classList.contains("jf-on")) return;
    if (!window.matchMedia("(max-width: 480px)").matches) return;
    if (panelOpen) panel.style.setProperty("display", "block", "important");
    else panel.style.display = "none";
  }

  function syncBadges() {
    var c = JARVIS_TODO.count;
    document.querySelectorAll(".jt-boss-badge").forEach(function (el) {
      el.textContent = c === null ? "" : String(c);
      el.style.display = (c !== null && c > 0) ? "" : "none";
    });
  }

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
       120ms tick 滚了等于没滚、键已消费，200ms 后异步数据撑高页面、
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
  /* ============ S3-1 panel batch: #33 in-view brand button ========
     Measured (evidence s3-1-panel/click-before + brand probe): the
     workbench's in-view brand button (.wb-workspace-btn) shows the
     workspace name — on the owner's machine that name is 贾维斯 —
     but its shell onClick opens the workspace-overview dialog
     （成员 / Bot / 协作空间）, not the Jarvis home. The sidebar and
     bottom-nav doors named 贾维斯 land on the 贾维斯 page (the chat
     main entry; F2-verified, name matches landing). Per the S3-1
     ruling the in-view brand button takes the same semantics: a tap
     goes home to the 贾维斯 page. Overlay route only — the shell's
     own click is intercepted in the capture phase and the real nav
     door is clicked instead; the workspace overview stays reachable
     from 成员与权限 / 办公室. */
  function goJarvisHome() {
    /* Fix-A (R4, G7): 首页 = 工作台。旧口查 .os-nav-item「贾维斯」/
       .os-bottom-nav，wb 壳中均为 0 个；改走 __jarvisNav("workbench")。 */
    if (typeof window.__jarvisNav === "function") { window.__jarvisNav("workbench"); return true; }
    location.hash = "#/p/workbench";
    return true;
  }
  function fixBrandButton() {
    var btn = document.querySelector(".wb-workspace-btn");
    if (btn) {
      /* R5 Fix-C (B-01 attr flip-flop): this tick re-asserted both
         strings in Chinese on every pass while the i18n overlay
         translated them back to English on its own pass, so the
         observed language flip-flopped with tick timing (v1 caught EN,
         v2 caught zh). Only fill when absent: after a React re-render
         the overlay re-translates the fresh Chinese values within its
         own debounce, and once translated they stay English. */
      if (!btn.getAttribute("aria-label")) btn.setAttribute("aria-label", "回贾维斯主页");
      if (!btn.title) btn.title = "贾维斯主页 · 聊天主入口";
    }
    if (!document._jtBrandBound) {
      document._jtBrandBound = true;
      document.addEventListener("click", function (ev) {
        var t = ev.target && ev.target.closest
          ? ev.target.closest(".wb-workspace-btn") : null;
        if (!t) return;
        ev.preventDefault();
        ev.stopPropagation();
        goJarvisHome();
      }, true);
    }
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
    if (document.querySelector(".wb-shell") && attempt()) return;
    /* Fix-A (R4): 去掉误调 navTo("操作台")——工作台已有 composer，
       无须先导航再轮询。已在工作台：点胶囊或直填；不在工作台：
       把文本暂存 sessionStorage 后回工作台，工作台挂载时填入。 */
    if (document.querySelector(".wb-shell") && fillComposer(text)) {
      toast("已把「" + text + "」填进输入框，发送即可");
      return;
    }
    try { sessionStorage.setItem("jarvis.pending-composer", text); } catch (e) {}
    if (typeof window.__jarvisNav === "function") window.__jarvisNav("workbench");
    else location.hash = "#/p/workbench";
    toast("已回工作台，「" + text + "」会填进输入框");
  }

  function makeItem(it) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "jt-hub-item";
    var s = document.createElement("span"); s.textContent = it.label; b.appendChild(s);
    if (it.badge) {
      var bd = document.createElement("span"); bd.className = "jt-boss-badge jt-item-badge";
      b.appendChild(bd);
    }
    b.addEventListener("click", function () {
      if (it.type === "nav") {
        /* F5: keep the panel open while the target nav button is still
           rendering — the item itself carries the waiting feedback and
           the panel closes only once the real click lands (or the
           bounded wait expires and says so). */
        navTo(it.target, b, function (ok) { if (ok) closePanel(); });
      } else {
        closePanel();
        skillTo(it.target);
      }
    });
    return b;
  }
  function buildPanel() {
    if (panel) return panel;
    panel = document.createElement("div");
    panel.id = "jt-boss-panel"; panel.className = "jt-boss-panel"; panel.style.display = "none";

    var head = document.createElement("div"); head.className = "jt-hub-head";
    var av = document.createElement("div"); av.className = "jt-boss-avatar"; av.textContent = "B";
    var who = document.createElement("div"); who.className = "jt-hub-who";
    var nm = document.createElement("div"); nm.className = "jt-hub-name"; nm.textContent = bossName();
    var rl = document.createElement("div"); rl.className = "jt-hub-role"; rl.textContent = "我的工作空间";
    who.appendChild(nm); who.appendChild(rl);
    var bd = document.createElement("span"); bd.className = "jt-boss-badge";
    head.appendChild(av); head.appendChild(who); head.appendChild(bd);
    panel.appendChild(head);

    var seg = document.createElement("div"); seg.className = "jt-seg";
    /* R6 closing fix A (W13): tab 数字大于标签、层级分明——标签与数字
       分 span，数字字号 17px 加粗（标签 13px）；计数值写死（与旧文案
       同值 9/23），无动态更新路径，改结构不影响计数。 */
    function segBtn(label, count) {
      var b = document.createElement("button"); b.type = "button";
      var l = document.createElement("span"); l.className = "jt-seg-label"; l.textContent = label;
      var c = document.createElement("span"); c.className = "jt-seg-count"; c.textContent = count;
      b.appendChild(l); b.appendChild(c); return b;
    }
    var dBtn = segBtn("日常", "9");
    var aBtn = segBtn("全部", "23");
    dBtn.addEventListener("click", function () { setFace("daily"); });
    aBtn.addEventListener("click", function () { setFace("all"); });
    seg.appendChild(dBtn); seg.appendChild(aBtn);
    panel.appendChild(seg);
    panel._dBtn = dBtn; panel._aBtn = aBtn;

    var daily = document.createElement("div"); daily.className = "jt-face jt-face-daily";
    var grid = document.createElement("div"); grid.className = "jt-daily-grid";
    DAILY.forEach(function (it) { grid.appendChild(makeItem(it)); });
    daily.appendChild(grid);
    panel.appendChild(daily);
    panel._daily = daily;

    var all = document.createElement("div"); all.className = "jt-face jt-face-all";
    ALL.forEach(function (g) {
      var lab = document.createElement("div"); lab.className = "jt-group-label"; lab.textContent = g.group;
      all.appendChild(lab);
      var list = document.createElement("div"); list.className = "jt-all-list";
      g.items.forEach(function (it) { list.appendChild(makeItem(it)); });
      if (g.collapsed) {
        list.style.display = "none";
        lab.classList.add("jt-group-label-toggle");
        lab.textContent = g.group + " · 点开";
        lab.addEventListener("click", function () {
          var open = list.style.display !== "none";
          list.style.display = open ? "none" : "";
          lab.textContent = g.group + (open ? " · 点开" : " · 收起");
        });
      }
      all.appendChild(list);
    });
    panel.appendChild(all);
    panel._all = all;

    var foot = document.createElement("div"); foot.className = "jt-hub-foot";
    var lo = document.createElement("button"); lo.type = "button"; lo.className = "jt-hub-logout";
    lo.textContent = "退出登录";
    lo.addEventListener("click", function () {
      /* Fix-A (R4): 单会话退出接 POST /v1/auth/logout（auth.py，
         吊销本次 token；refresh_token 一并吊销）。旧口轮询
         .os-logout，wb 壳中为 0 个，永不退出。绝不调 logout-all
         （退出全部设备只在 我的账号与安全 页内由用户自选）。 */
      var token = "", refresh = "";
      try {
        var raw = localStorage.getItem("jarvis.session") ||
                  sessionStorage.getItem("jarvis.session.tab") || "";
        var s = raw ? JSON.parse(raw) : null;
        if (s) { token = s.token || ""; refresh = s.refreshToken || ""; }
      } catch (e) {}
      function finish() {
        try {
          localStorage.removeItem("jarvis.session");
          sessionStorage.removeItem("jarvis.session.tab");
        } catch (e) {}
        closePanel();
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
    });
    foot.appendChild(lo);
    panel.appendChild(foot);

    document.body.appendChild(panel);
    setFace("daily");
    syncBadges();
    return panel;
  }
  function setFace(f) {
    panelFace = f;
    if (!panel) return;
    panel._daily.style.display = f === "daily" ? "" : "none";
    panel._all.style.display = f === "all" ? "" : "none";
    panel._dBtn.classList.toggle("jt-seg-on", f === "daily");
    panel._aBtn.classList.toggle("jt-seg-on", f === "all");
  }
  function openPanel() {
    buildPanel();
    panel.style.display = "";
    panelOpen = true;
    /* R6 closing fix A (W13): 面板打开时推开聊天列（见 jarvis-theme.css
       的 jt-boss-open 规则），气泡文字让出浮层宽度，不再被面板边缘切断。 */
    document.body.classList.add("jt-boss-open");
    syncBadges();
    var nm = panel.querySelector(".jt-hub-name"); if (nm) nm.textContent = bossName();
    /* D-R5：键盘可达——打开面板把焦点送进面板第一个可聚焦元素，
       不让焦点留在面板外的卡片上（屏幕阅读器/Tab 用户找不到入口）。 */
    var first = panel.querySelector(".jt-seg button, .jt-hub-item, button");
    if (first) first.focus();
  }
  function closePanel() {
    document.body.classList.remove("jt-boss-open");
    if (panel) {
      /* 焦点还在面板里时先还给 Boss 卡，再隐藏，避免焦点掉回 body。 */
      if (panel.contains(document.activeElement)) {
        var card = document.getElementById("jt-boss-card") ||
                   document.getElementById("jt-boss-float");
        if (card) card.focus();
      }
      panel.style.display = "none";
    }
    panelOpen = false;
  }

  function makeBossCard(extraClass) {
    var card = document.createElement("button");
    card.type = "button"; card.className = "jt-boss-card " + (extraClass || "");
    var av = document.createElement("span"); av.className = "jt-boss-avatar"; av.textContent = "B";
    var tx = document.createElement("span"); tx.className = "jt-boss-text";
    var n1 = document.createElement("span"); n1.className = "jt-boss-name"; n1.textContent = bossName();
    var n2 = document.createElement("span"); n2.className = "jt-boss-role"; n2.textContent = "我的工作空间";
    tx.appendChild(n1); tx.appendChild(n2);
    var bd = document.createElement("span"); bd.className = "jt-boss-badge";
    var ch = document.createElement("span"); ch.className = "jt-boss-chev"; ch.textContent = "⌃";
    card.appendChild(av); card.appendChild(tx); card.appendChild(bd); card.appendChild(ch);
    card.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (panelOpen) closePanel(); else openPanel();
    });
    return card;
  }
  function ensureBoss() {
    var rail = document.querySelector(".wb-rail");
    var floatCard = document.getElementById("jt-boss-float");
    if (rail) {
      if (floatCard) floatCard.remove();
      if (!document.getElementById("jt-boss-card")) {
        var card = makeBossCard(""); card.id = "jt-boss-card";
        rail.appendChild(card);
        syncBadges();
      }
    } else if (document.querySelector(".os-app")) {
      if (!floatCard && !document.getElementById("jt-boss-card")) {
        var f = makeBossCard("jt-boss-float"); f.id = "jt-boss-float";
        document.body.appendChild(f);
        syncBadges();
      }
    }
  }

  document.addEventListener("click", function (ev) {
    if (!ev.target.closest || !ev.target.closest(".jt-menu")) closeMenu();
    if (panelOpen && panel && !panel.contains(ev.target) &&
        !ev.target.closest(".jt-boss-card")) closePanel();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { closeMenu(); closePanel(); }
  });

  var pending = false;
  function onBodyMutations() {
    if (pending) return; pending = true;
    /* DOM-local upkeep only. Backend sync must NOT ride the mutation
       observer: the console mutates constantly, and each sync re-render
       mutated the DOM again — a self-sustaining ~13 req/s loop that
       tripped the gateway's global rate limit (429s in normal use). */
    setTimeout(function () { pending = false; ensureGroups(); ensureBoss(); syncBadges(); fixBell(); fixPageTitle(); fixEnterpriseApiLine(); fixLogin(); fixWizardGate(); fixTopbar(); fixTextSwaps(); fixEntryDedup(); fixBrandButton(); fixChatKey(); fixSettings(); fixCapability(); fixAccount(); fixAbout(); fixRecoveryDialog(); fixAlerts(); ensureMobile(); fixMobilePanel(); scrollPendingAnchor(); }, 120);
  }
  /* ---------- V2(b) 简报播报播放器 ----------
   * 聊天里说「播报简报」后，后端合成语音并置 ready；这里轮询待播，
   * 逐段拉 wav 播放（浏览器出声）。停止：点小条上的「停止」或聊天
   * 里说「停」——服务端状态变 stopped，段间检查即停。浏览器若拦
   * 自动播放，小条变成「点这里听简报」，点一下继续。 */
  var bcState = { playingId: "", doneId: "", audio: null, localStop: false };
  function bcChip() {
    var chip = document.getElementById("jt-broadcast-chip");
    if (chip) return chip;
    chip = document.createElement("div");
    chip.id = "jt-broadcast-chip";
    chip.setAttribute("style",
      "position:fixed;left:50%;bottom:84px;transform:translateX(-50%);z-index:9999;" +
      "display:none;align-items:center;gap:10px;padding:8px 14px;border-radius:999px;" +
      "background:rgba(255,255,255,.95);color:#1A1A1A;border:1px solid rgba(232,130,30,.5);" +
      "font-size:13px;box-shadow:0 6px 24px rgba(0,0,0,.35)");
    chip.innerHTML = "<span id=\"jt-broadcast-label\">正在播报简报…</span>" +
      "<button type=\"button\" id=\"jt-broadcast-stop\" style=\"background:#E8821E;" +
      "color:#FFFFFF;border:0;border-radius:999px;padding:4px 12px;cursor:pointer;" +
      "font-size:13px\">停止</button>";
    document.body.appendChild(chip);
    chip.querySelector("#jt-broadcast-stop").addEventListener("click", function () {
      if (bcState.playingId) bcStop();
    });
    return chip;
  }
  function bcShow(label, btnText) {
    var chip = bcChip();
    chip.style.display = "flex";
    chip.querySelector("#jt-broadcast-label").textContent = label;
    chip.querySelector("#jt-broadcast-stop").textContent = btnText || "停止";
  }
  function bcHide() {
    var chip = document.getElementById("jt-broadcast-chip");
    if (chip) chip.style.display = "none";
  }
  function bcStop() {
    bcState.localStop = true;
    if (bcState.audio) { try { bcState.audio.pause(); } catch (e) {} }
    api("/v1/briefing/broadcast/stop", { method: "POST" });
    bcHide();
  }
  function bcFetchAudio(id, index) {
    var t = sessionToken();
    return fetch("/v1/briefing/broadcast/" + id + "/audio/" + index, {
      headers: { "X-Jarvis-Token": "Bearer " + t, "Authorization": "Bearer " + t }
    }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.blob();
    });
  }
  function bcPlayChunk(id, index) {
    return bcFetchAudio(id, index).then(function (blob) {
      return new Promise(function (resolve) {
        var url = URL.createObjectURL(blob);
        var audio = new Audio(url);
        bcState.audio = audio;
        var done = false;
        function finish(ok) {
          if (done) return;
          done = true;
          URL.revokeObjectURL(url);
          resolve(ok);
        }
        audio.addEventListener("ended", function () { finish(true); });
        audio.addEventListener("error", function () { finish(false); });
        var p = audio.play();
        if (p && p.catch) p.catch(function () {
          bcShow("简报已备好，点右边按钮开始听", "听简报");
          var btn = document.querySelector("#jt-broadcast-stop");
          function resume() {
            btn.removeEventListener("click", resume);
            bcShow("正在播报简报…", "停止");
            audio.play().catch(function () { finish(false); });
          }
          btn.addEventListener("click", resume);
        });
      });
    }).catch(function () { return false; });
  }
  function bcPlayAll(pending) {
    var id = pending.broadcast_id;
    bcState.playingId = id;
    bcState.localStop = false;
    bcShow("正在播报简报…", "停止");
    var chain = Promise.resolve(true);
    var makeStep = function (idx) {
      return function () {
        if (bcState.localStop || bcState.playingId !== id) return false;
        return api("/v1/briefing/broadcast/status").then(function (st) {
          if (st && st.status === "stopped") { bcState.localStop = true; return false; }
          return bcPlayChunk(id, idx);
        });
      };
    };
    for (var i = 0; i < pending.chunks; i++) chain = chain.then(makeStep(i));
    chain.then(function () {
      if (bcState.playingId === id) {
        bcState.playingId = "";
        bcState.doneId = id;
        bcHide();
        api("/v1/briefing/broadcast/" + id + "/played", { method: "POST" });
      }
    });
  }
  function pollBroadcast() {
    if (bcState.playingId) return;
    api("/v1/briefing/broadcast/pending").then(function (r) {
      var p = r && r.pending;
      if (!p || !p.broadcast_id) return;
      if (p.broadcast_id === bcState.doneId) return;
      bcPlayAll(p);
    });
  }

  /* ---------- V2(c) 手机推送：本机订阅助手 ----------
   * 总开关在服务端（聊天一句话开/关）。开关开着、且这台设备的浏览器
   * 还没订阅时，右下角出一条「开启本机推送」——点它才走浏览器授权
   * （权限请求必须由用户手势触发，系统不许代劳）。订阅完成后小条
   * 消失；关了总开关也不再出现。 */
  function urlB64ToUint8(b64) {
    var pad = "=".repeat((4 - (b64.length % 4)) % 4);
    var raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
    var arr = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
    return arr;
  }
  function pushChipShow() {
    if (document.getElementById("jt-push-chip")) return;
    var chip = document.createElement("div");
    chip.id = "jt-push-chip";
    chip.setAttribute("style",
      "position:fixed;right:14px;bottom:84px;z-index:9999;display:flex;" +
      "align-items:center;gap:10px;padding:8px 14px;border-radius:999px;" +
      "background:rgba(255,255,255,.95);color:#1A1A1A;border:1px solid rgba(232,130,30,.5);" +
      "font-size:13px;box-shadow:0 6px 24px rgba(0,0,0,.35)");
    chip.innerHTML = "<span>想在这台设备上收提醒推送？</span>" +
      "<button type=\"button\" style=\"background:#E8821E;color:#FFFFFF;border:0;" +
      "border-radius:999px;padding:4px 12px;cursor:pointer;font-size:13px\">开启本机推送</button>";
    chip.querySelector("button").addEventListener("click", function () {
      chip.remove();
      subscribePushHere();
    });
    document.body.appendChild(chip);
  }
  function subscribePushHere() {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
    api("/v1/push/vapid-key").then(function (r) {
      if (!r || !r.public_key) return;
      navigator.serviceWorker.register("/v1/push/sw.js", { scope: "/push/" })
        .then(function (reg) {
          return Notification.requestPermission().then(function (perm) {
            if (perm !== "granted") return null;
            return reg.pushManager.subscribe({
              userVisibleOnly: true,
              applicationServerKey: urlB64ToUint8(r.public_key)
            });
          });
        })
        .then(function (sub) {
          if (!sub) return;
          api("/v1/push/subscriptions", {
            method: "POST", body: JSON.stringify(sub.toJSON())
          });
        })
        .catch(function () {});
    });
  }
  function pollPushOffer() {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
    if (typeof Notification === "undefined" || Notification.permission === "denied") return;
    api("/v1/push/status").then(function (st) {
      if (!st || !st.enabled) return;
      if (st.subscriptions_here > 0) return;
      navigator.serviceWorker.getRegistration("/push/")
        .then(function (reg) {
          if (!reg) { pushChipShow(); return; }
          reg.pushManager.getSubscription().then(function (sub) {
            if (!sub) pushChipShow();
          });
        })
        .catch(function () {});
    });
  }

  /* ============ S3-2 手机批文：推送深链落点 ============
     待批推送的深链是 /?approval=<id>（后端 approval_push 下发，SW
     点击时按 payload.url 打开）。点开后本 overlay 把 id 发布为
     window.JARVIS_APPROVAL_LINK 并导航到既有「待办审批」处置面——
     批/驳仍在那一面完成、写回同一审批账，这里不建第二套状态。
     导航目标还没渲染出来（未登录/慢网）时有界轮询，超时静默放弃
     （机主仍可从待办审批角标进去）。 */
  var approvalLinkDone = false;
  function openApprovalDeepLink() {
    if (approvalLinkDone) return;
    var m = /[?&]approval=([^&]+)/.exec(window.location.search || "");
    if (!m) { approvalLinkDone = true; return; }
    var id = "";
    try { id = decodeURIComponent(m[1]); } catch (e) { id = m[1]; }
    if (!id) { approvalLinkDone = true; return; }
    window.JARVIS_APPROVAL_LINK = id;
    /* S3-2 PUSH2：apr_* 是试用期闸门审批，不在工作流审批账里——待办
       审批面处置不了它。深链落点除导航外，再向闸门审批面
       （/v1/gate-approvals，与推送文案同源字段）查这一条并渲染
       闸门审批卡，批/驳调新端点写回同一闸门账（ProbationGate.decide
       计数/放权都在后端），处置结果与桌面端一致。 */
    var isGate = id.indexOf("apr_") === 0;
    if (isGate) renderGateApprovalCard(id);
    /* Fix-A (R4, G1): 待办审批无独立页，落点为工作台（待批卡由
       工作台自动拉取）；旧口轮询 .os-nav-item「待办审批」，wb 壳
       中为 0 个。 */
    navTo("待办审批");
    approvalLinkDone = true;
  }

  /* 闸门审批卡：字段与 workflow 审批卡同为人话口径（批什么、哪个 Bot
     提交、动作摘要、风险级、试用期达标进度）。api() 未登录时返回 null，
     有界重试等登录完成；查不到（已处置/他人账号）时静默不渲染，不假装。 */
  function renderGateApprovalCard(id) {
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      api("/v1/gate-approvals/" + encodeURIComponent(id)).then(function (res) {
        if (res && res.approval) {
          clearInterval(iv);
          drawGateApprovalCard(res.approval);
        } else if (tries > 75) { /* ~15s at 200ms */
          clearInterval(iv);
        }
      });
    }, 200);
  }

  function drawGateApprovalCard(item) {
    if (document.getElementById("jarvis-gate-approval-card")) return;
    var card = document.createElement("div");
    card.id = "jarvis-gate-approval-card";
    card.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:9999;" +
      "max-width:360px;padding:14px 16px;border-radius:12px;" +
      "background:var(--hatch-widget-surface,#fff);color:var(--hatch-widget-text,#222);" +
      "border:1px solid var(--hatch-widget-border,#ddd);" +
      "box-shadow:0 8px 28px rgba(0,0,0,.18);font-size:14px;line-height:1.5;";
    var title = document.createElement("div");
    title.style.cssText = "font-weight:600;margin-bottom:6px;";
    title.textContent = "试用期审批待批：" + (item.subject || "试用期动作");
    card.appendChild(title);
    var lines = [];
    if (item.bot) lines.push(item.bot + " 申请");
    if (item.action) lines.push("动作：" + item.action);
    if (item.risk_level) lines.push("风险级：" + item.risk_level);
    if (item.probation) {
      lines.push("试用期进度：连续通过 " + item.probation.approved_streak +
        " / " + item.probation.required_streak + " 件达标升一级");
    }
    lines.forEach(function (text) {
      var row = document.createElement("div");
      row.textContent = text;
      card.appendChild(row);
    });
    var status = document.createElement("div");
    status.style.cssText = "margin-top:8px;";
    card.appendChild(status);
    var btnRow = document.createElement("div");
    btnRow.style.cssText = "margin-top:10px;display:flex;gap:8px;";
    function decide(path, doneText) {
      approveBtn.disabled = true;
      rejectBtn.disabled = true;
      api("/v1/gate-approvals/" + encodeURIComponent(item.id) + path, {
        method: "POST", body: JSON.stringify({})
      }).then(function (res) {
        if (res && res.approval) {
          status.textContent = doneText;
          if (res.probation && res.approval.promoted_to) {
            status.textContent += "（已升一级：" + res.approval.promoted_to + "）";
          }
          btnRow.style.display = "none";
        } else {
          status.textContent = "处置没成功：可能已被处理或无权处置，请到待办审批核对。";
          approveBtn.disabled = false;
          rejectBtn.disabled = false;
        }
      });
    }
    var approveBtn = document.createElement("button");
    approveBtn.textContent = "批准";
    approveBtn.addEventListener("click", function () { decide("/approve", "已批准。"); });
    var rejectBtn = document.createElement("button");
    rejectBtn.textContent = "驳回";
    rejectBtn.addEventListener("click", function () { decide("/reject", "已驳回。"); });
    if (item.can_decide === false) {
      approveBtn.disabled = true;
      rejectBtn.disabled = true;
      status.textContent = "你不在本审批的审批人范围内。";
    }
    btnRow.appendChild(approveBtn);
    btnRow.appendChild(rejectBtn);
    card.appendChild(btnRow);
    document.body.appendChild(card);
  }

  function boot() {
    ensureGroups(); ensureBoss(); syncBadges(); fixLogin(); fixWizardGate(); fixTopbar(); fixBrandButton(); ensureMobile();
    openApprovalDeepLink();
    /* F5 shell-first keep-alive: the Boss entry shell must not depend
       on backend data or on a single mutation-observer pass landing —
       re-assert it briefly after boot (idempotent) so a host container
       that renders late under slow networks still gets its card. */
    var bossIv = setInterval(ensureBoss, 500);
    setTimeout(function () { clearInterval(bossIv); }, 30000);
    window.addEventListener("resize", syncMobileMode);
    window.addEventListener("resize", fixWizardGate);
    pollTodoCount(); pollAuditDev();
    [4000, 12000].forEach(function (delay) {
      setTimeout(function () { pollTodoCount(); pollAuditDev(); }, delay);
    });
    setInterval(pollTodoCount, 15000);
    setInterval(pollAuditDev, 30000);
    syncFromBackend();
    /* The console logs in SPA-style (no page reload), so at boot there is
       usually no session token yet and the first sync no-ops, leaving the
       rail in local-fallback mode (backendOk=false) until the 60s tick:
       groups invisible after login, and creates/deletes silently local
       for up to a minute. Retry briefly until the first sync lands;
       the signature check in syncFromBackend makes retries that find
       no change cost one GET and no re-render. */
    [1500, 4000, 10000, 25000].forEach(function (delay) {
      setTimeout(function () { if (!backendOk) syncFromBackend(); }, delay);
    });
    setInterval(syncFromBackend, 60000);
    setInterval(pollBroadcast, 4000);
    setInterval(pollPushOffer, 60000);
    setTimeout(pollPushOffer, 5000);
    window.addEventListener("focus", syncFromBackend);
    if (document.body) window.__jarvisObserve(document.body, { childList: true, subtree: true }, onBodyMutations);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
