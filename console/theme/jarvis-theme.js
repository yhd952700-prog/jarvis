/* Jarvis theme overlay — right-click groups for the workbench left rail.
   Page layer only: groups live in this browser's localStorage
   (key jarvis.theme.groups.v1). They are NOT written to the gateway
   backend, so they persist across reloads on this machine/browser but
   do not sync across devices. Native Bot/group data is untouched. */
(function () {
  "use strict";
  var KEY = "jarvis.theme.groups.v1";

  function load() {
    try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function save(groups) {
    try { localStorage.setItem(KEY, JSON.stringify(groups)); } catch (e) {}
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
        if (it) { it.folded = !it.folded; save(gs); renderGroups(); }
      });
      wrap.appendChild(head);
      if (!g.folded) {
        var body = document.createElement("div"); body.className = "jt-group-body";
        body.textContent = "（空分组 — 右键分组可重命名 / 删除）";
        wrap.appendChild(body);
      }
      host.appendChild(wrap);
    });
  }

  function createGroup() {
    var name = window.prompt("新建分组 — 输入分组名", "新分组");
    if (name === null) return;
    name = (name || "").trim() || "新分组";
    var gs = load();
    gs.push({ id: "g" + Date.now().toString(36), name: name, folded: false });
    save(gs); renderGroups(); toast("已新建分组「" + name + "」");
  }
  function renameGroup(id) {
    var gs = load(); var it = gs.find(function (x) { return x.id === id; }); if (!it) return;
    var name = window.prompt("重命名分组", it.name);
    if (name === null) return;
    it.name = (name || "").trim() || it.name; save(gs); renderGroups();
  }
  function deleteGroup(id) {
    var gs = load().filter(function (x) { return x.id !== id; });
    save(gs); renderGroups(); toast("分组已删除");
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

  function ensureInjected() {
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
            { label: "新建 Bot（走原生创建，主题层未接管）", fn: function () {
                toast("Bot 创建仍用原生流程 — 本主题只接管分组的页面层展示");
              } }
          ]);
        }
      });
    }
  }

  document.addEventListener("click", function (ev) {
    if (!ev.target.closest || !ev.target.closest(".jt-menu")) closeMenu();
  });
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape") closeMenu(); });

  var pending = false;
  var obs = new MutationObserver(function () {
    if (pending) return; pending = true;
    setTimeout(function () { pending = false; ensureInjected(); }, 120);
  });
  function boot() {
    ensureInjected();
    if (document.body) obs.observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
