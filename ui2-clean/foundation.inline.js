/* JarvisClean 地基（清理版基线重做·第一模块，2026-12-18）
   唯一新全局 window.JarvisClean；后续模块一律挂 JarvisClean.*，
   禁同名全局覆盖（register 拒绝覆盖并登记冲突）、禁 DOM 变更观察器、
   禁重复 ID（auditIds 可查）。本文件为源，构建时逐字内联进 index.html
   首个 script，build-candidate.py 校验内联副本与本文件一致防漂移。
   职责：①旧 localStorage 安全迁移——备份原文（凭证字段脱敏）+ schema
   标记 + 坏字段隔离，数据不丢、幂等、绝不抛错杀主脚本；
   ②真/演示标识机制——mode + features 注册表 + 可见徽标；
   ③adapter 单接缝模式判定结果登记（判定本身在 adapter 内）。 */
(function () {
  "use strict";
  if (window.JarvisClean) { /* 同名全局覆盖防护：保留首个，登记冲突 */
    try {
      window.JarvisClean.conflicts =
        (window.JarvisClean.conflicts || []).concat(["JarvisClean redefined ignored"]);
    } catch (e) { /* 忽略 */ }
    return;
  }

  var SCHEMA = 2;
  var BACKUP_SUFFIX = ".pre-migration-20261218";
  var ISO_SUFFIX = ".isolated-20261218";
  var SCHEMA_KEY = "jarvis-clean-schema";
  var report = { schema: SCHEMA, keys: {}, isolated: 0, backups: [] };
  var conflicts = [];

  /* 单 dispatch 事件层（第七批片C）：同 target+type+capture+passive
     只注册一个原生监听，handler 按注册序执行、异常隔离上报、
     stopImmediatePropagation 停剩余（原生同节点语义）、once/off
     支持；WeakMap 桶使临时节点（弹窗遮罩等）可回收。onReady 为
     DOMContentLoaded 单入口（loading 时排队、已就绪立即执行）。 */
  var eventBuckets = new WeakMap();
  function dispatchEvent(bucket, ev) {
    var immediate = false;
    var origImmediate = ev.stopImmediatePropagation;
    ev.stopImmediatePropagation = function () {
      immediate = true;
      return origImmediate.call(ev);
    };
    try {
      var list = bucket.handlers.slice();
      for (var i = 0; i < list.length; i++) {
        if (immediate) break;
        if (!list[i].active) continue;
        if (list[i].once) list[i].active = false;
        try { list[i].fn.call(bucket.target, ev); }
        catch (e) { console.error("[JarvisClean.on]", bucket.type, e); }
      }
    } finally {
      ev.stopImmediatePropagation = origImmediate;
    }
  }
  function on(target, type, fn, opts) {
    opts = opts || {};
    var capture = !!opts.capture, passive = !!opts.passive;
    var buckets = eventBuckets.get(target);
    if (!buckets) { buckets = []; eventBuckets.set(target, buckets); }
    var bucket = null;
    for (var i = 0; i < buckets.length; i++) {
      var b = buckets[i];
      if (b.type === type && b.capture === capture && b.passive === passive) {
        bucket = b; break;
      }
    }
    if (!bucket) {
      bucket = { target: target, type: type, capture: capture,
                 passive: passive, handlers: [] };
      buckets.push(bucket);
      var nativeOpts = { capture: capture };
      if (passive) nativeOpts.passive = true;
      target.addEventListener(type, function (ev) {
        dispatchEvent(bucket, ev);
      }, nativeOpts);
    }
    var entry = { fn: fn, active: true, once: !!opts.once };
    bucket.handlers.push(entry);
    return function off() { entry.active = false; };
  }
  function onReady(fn) {
    if (document.readyState === "loading") on(document, "DOMContentLoaded", fn);
    else fn();
  }

  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }

  /* 备份原文：已存在备份绝不覆盖（首份原文最可信）。
     凭证卫生：旧数据若含 api_key/key/token 等字段，备份前脱敏，
     不把凭证复制扩散到新键（原键本身随后由归一化清掉凭证字段）。 */
  var CRED_KEYS = ["api_key", "apiKey", "key", "token", "access_token", "password", "secret"];
  function redactCreds(v, depth) {
    if (!v || typeof v !== "object" || depth > 4) return v;
    if (Array.isArray(v)) return v.map(function (x) { return redactCreds(x, depth + 1); });
    var out = {};
    Object.keys(v).forEach(function (k) {
      out[k] = CRED_KEYS.indexOf(k) >= 0 ? "[redacted]" : redactCreds(v[k], depth + 1);
    });
    return out;
  }
  function backup(key, raw) {
    if (raw == null) return;
    var bk = key + BACKUP_SUFFIX;
    if (lsGet(bk) != null) return;
    var text = raw;
    try { text = JSON.stringify(redactCreds(JSON.parse(raw), 0)); } catch (e) { /* 非 JSON 原文照存 */ }
    if (lsSet(bk, text)) report.backups.push(bk);
  }
  function isolate(bucket, path, value) {
    bucket.push({ path: path, value: value });
    report.isolated++;
  }
  /* 字符串字段归一：字符串保留；数字/布尔转字符串；缺失填默认；
     对象/数组属坏字段——隔离原件、填默认，绝不丢数据也不崩渲染。 */
  function normStr(obj, field, dflt, path, bucket, changed) {
    var v = obj[field];
    if (typeof v === "string") return changed;
    if (v == null) { obj[field] = dflt; return true; }
    if (typeof v === "number" || typeof v === "boolean") { obj[field] = String(v); return true; }
    isolate(bucket, path + "." + field, v);
    obj[field] = dflt;
    return true;
  }
  function normArr(obj, field, path, bucket, changed) {
    if (Array.isArray(obj[field])) return changed;
    if (obj[field] != null) isolate(bucket, path + "." + field, obj[field]);
    obj[field] = [];
    return true;
  }

  var UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-/i;
  function newUuid() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
      var r = Math.random() * 16 | 0;
      return (c === "x" ? r : (r & 3 | 8)).toString(16);
    });
  }
  function normEmployee(e, idx, bucket) {
    var changed = false, path = "employees[" + idx + "]";
    changed = normStr(e, "id", "legacy-" + (idx + 1), path, bucket, changed);
    if (!e.id) { e.id = "legacy-" + (idx + 1); changed = true; }
    changed = normStr(e, "name", "未命名员工", path, bucket, changed);
    changed = normStr(e, "role", "", path, bucket, changed);
    changed = normStr(e, "desc", "", path, bucket, changed);
    changed = normStr(e, "dept", "未分部门", path, bucket, changed);
    changed = normStr(e, "status", "idle", path, bucket, changed);
    if (typeof e.paused !== "boolean") { e.paused = !!e.paused; changed = true; }
    ["model", "backupModel", "memoryScope", "providerId", "parentAgentId",
     "permProfile", "approval", "perm", "avatar_id", "birthday", "companyId"]
      .forEach(function (f) {
        if (e[f] != null && typeof e[f] !== "string") {
          if (typeof e[f] === "number" || typeof e[f] === "boolean") e[f] = String(e[f]);
          else { isolate(bucket, path + "." + f, e[f]); delete e[f]; }
          changed = true;
        }
      });
    if (e.skills != null && typeof e.skills !== "string") {
      if (Array.isArray(e.skills)) e.skills = e.skills.map(String).join("、");
      else { isolate(bucket, path + ".skills", e.skills); delete e.skills; }
      changed = true;
    }
    if (e.notifyEvents != null && !Array.isArray(e.notifyEvents)) {
      isolate(bucket, path + ".notifyEvents", e.notifyEvents);
      delete e.notifyEvents; changed = true;
    }
    /* 根因种子形状：advancedConfig.skills_tools.connected_apps 非空而
       disabled_apps 缺失/非数组。connected_apps 原样保留，
       disabled_apps 补 []（坏型先隔离），其余未知字段一律不动。 */
    if (e.advancedConfig != null) {
      if (!isObj(e.advancedConfig)) {
        isolate(bucket, path + ".advancedConfig", e.advancedConfig);
        e.advancedConfig = {}; changed = true;
      }
      var st = e.advancedConfig.skills_tools;
      if (st != null) {
        if (!isObj(st)) {
          isolate(bucket, path + ".advancedConfig.skills_tools", st);
          st = e.advancedConfig.skills_tools = {}; changed = true;
        }
        changed = normArr(st, "connected_apps", path + ".advancedConfig.skills_tools", bucket, changed);
        changed = normArr(st, "disabled_apps", path + ".advancedConfig.skills_tools", bucket, changed);
      }
    }
    return changed;
  }

  function normState(v, bucket) {
    if (!isObj(v)) { isolate(bucket, "state", v); v = {}; }
    var changed = false;
    if (!Array.isArray(v.employees)) {
      if (v.employees != null) isolate(bucket, "employees", v.employees);
      v.employees = []; changed = true;
    }
    var kept = [];
    v.employees.forEach(function (e, i) {
      if (!isObj(e)) { isolate(bucket, "employees[" + i + "]", e); changed = true; return; }
      if (normEmployee(e, kept.length, bucket)) changed = true;
      kept.push(e);
    });
    v.employees = kept;
    /* 稳定 ID：旧版 migrateIds 每载给非 UUID 员工换新 id 却不落盘，
       id 跨刷新漂移、聊天重键。迁移期一次性换 UUID 并落盘，
       旧 id 存 _legacyId，聊天随键迁移，sessionId/parentAgentId 补齐落盘。 */
    kept.forEach(function (e) {
      if (!UUID_RE.test(e.id)) {
        var oldId = e.id;
        e._legacyId = oldId;
        e.id = newUuid();
        if (isObj(v.chats) && Array.isArray(v.chats[oldId])) {
          v.chats[e.id] = (Array.isArray(v.chats[e.id]) ? v.chats[e.id] : [])
            .concat(v.chats[oldId]);
          delete v.chats[oldId];
        }
        changed = true;
      }
      if (!e.sessionId || typeof e.sessionId !== "string") {
        e.sessionId = "sess-" + newUuid(); changed = true;
      }
      if (e.parentAgentId == null) { e.parentAgentId = "jarvis"; changed = true; }
    });
    if (!isObj(v.chats)) {
      if (v.chats != null) isolate(bucket, "chats", v.chats);
      v.chats = {}; changed = true;
    }
    Object.keys(v.chats).forEach(function (cid) {
      var list = v.chats[cid];
      if (!Array.isArray(list)) {
        isolate(bucket, "chats." + cid, list); v.chats[cid] = []; changed = true; return;
      }
      var msgs = [];
      list.forEach(function (m, i) {
        if (!isObj(m)) { isolate(bucket, "chats." + cid + "[" + i + "]", m); changed = true; return; }
        ["from", "text", "time", "kind"].forEach(function (f) {
          if (m[f] != null && typeof m[f] !== "string") {
            if (typeof m[f] === "number" || typeof m[f] === "boolean") m[f] = String(m[f]);
            else { isolate(bucket, "chats." + cid + "[" + i + "]." + f, m[f]); m[f] = ""; }
            changed = true;
          }
        });
        msgs.push(m);
      });
      v.chats[cid] = msgs;
    });
    changed = normArr(v, "archived", "state", bucket, changed);
    if (bucket.length) {
      v._isolated = (Array.isArray(v._isolated) ? v._isolated : []).concat(bucket);
      changed = true;
    }
    if (v._schemaVersion !== SCHEMA) { v._schemaVersion = SCHEMA; changed = true; }
    return { value: v, changed: changed };
  }

  function normProviders(v, bucket) {
    if (!Array.isArray(v)) { isolate(bucket, "providers", v); return { value: [], changed: true }; }
    var changed = false, kept = [];
    v.forEach(function (p, i) {
      if (!isObj(p) || p.provider_id == null || typeof p.provider_id === "object") {
        isolate(bucket, "providers[" + i + "]", redactCreds(p, 0)); changed = true; return;
      }
      if (typeof p.provider_id !== "string") { p.provider_id = String(p.provider_id); changed = true; }
      CRED_KEYS.forEach(function (k) {
        if (k in p) { delete p[k]; changed = true; } /* 凭证值不留存、不隔离复制 */
      });
      kept.push(p);
    });
    return { value: kept, changed: changed };
  }

  function normCompanies(v, bucket) {
    if (!Array.isArray(v)) { isolate(bucket, "companies", v); return { value: [], changed: true }; }
    var changed = false, kept = [];
    v.forEach(function (c, i) {
      if (!isObj(c)) { isolate(bucket, "companies[" + i + "]", c); changed = true; return; }
      var path = "companies[" + i + "]";
      changed = normStr(c, "id", "legacy-co-" + (i + 1), path, bucket, changed);
      changed = normStr(c, "name", "未命名空间", path, bucket, changed);
      ["members", "tasks", "msgs", "outputs", "acts"].forEach(function (f) {
        changed = normArr(c, f, path, bucket, changed);
      });
      kept.push(c);
    });
    return { value: kept, changed: changed };
  }

  function normBudget(v, bucket) {
    if (!isObj(v)) { isolate(bucket, "budget", v); return { value: {}, changed: true }; }
    var changed = false;
    if (v.global != null && typeof v.global !== "number") {
      var n = Number(v.global);
      if (isFinite(n)) v.global = n;
      else { isolate(bucket, "budget.global", v.global); delete v.global; }
      changed = true;
    }
    if (v.fired != null && !isObj(v.fired)) {
      isolate(bucket, "budget.fired", v.fired); v.fired = {}; changed = true;
    }
    return { value: v, changed: changed };
  }

  /* 已知键注册表：新模块新增持久化键必须在此登记归一化器，
     未登记的旧键一律不碰（不删、不改）。 */
  var KEYS = {
    "jarvis-avatar-studio-employees-v1": { norm: normState, fallback: function () {
      return { employees: [], chats: {}, archived: [], _schemaVersion: SCHEMA }; } },
    "jarvis-ui8-modelhub-v1": { norm: normProviders, fallback: function () { return []; } },
    "jarvis-companies-v1": { norm: normCompanies, fallback: function () { return []; } },
    "jarvis-budget-soft-v1": { norm: normBudget, fallback: function () { return {}; } }
  };

  function persistIsolated(key, bucket) {
    if (!bucket.length) return;
    var ik = key + ISO_SUFFIX, prev = [];
    try { prev = JSON.parse(lsGet(ik) || "[]"); if (!Array.isArray(prev)) prev = []; }
    catch (e) { prev = []; }
    lsSet(ik, JSON.stringify(prev.concat(bucket)));
  }

  function migrateKey(key) {
    var spec = KEYS[key], raw = lsGet(key);
    if (raw == null) { report.keys[key] = "absent"; return; }
    var parsed;
    try { parsed = JSON.parse(raw); }
    catch (e) {
      backup(key, raw);
      var bucket = [];
      isolate(bucket, key + " (unparseable)", raw);
      persistIsolated(key, bucket);
      lsSet(key, JSON.stringify(spec.fallback()));
      report.keys[key] = "recovered-parse-error";
      return;
    }
    var bucket2 = [], out;
    try { out = spec.norm(parsed, bucket2); }
    catch (e) { /* 归一化本身绝不杀页面：备份原文、降级空值、登记 */
      backup(key, raw);
      var b3 = [];
      isolate(b3, key + " (normalize-error: " + (e && e.message) + ")", redactCreds(parsed, 0));
      persistIsolated(key, b3);
      lsSet(key, JSON.stringify(spec.fallback()));
      report.keys[key] = "recovered-normalize-error";
      return;
    }
    if (out.changed) {
      backup(key, raw);
      persistIsolated(key, bucket2);
      lsSet(key, JSON.stringify(out.value));
      report.keys[key] = "migrated";
    } else {
      report.keys[key] = "ok";
    }
  }

  function migrateAll() {
    Object.keys(KEYS).forEach(function (k) {
      try { migrateKey(k); } catch (e) { report.keys[k] = "error:" + (e && e.message); }
    });
    var marker = { version: SCHEMA, updatedAt: new Date().toISOString(), keys: report.keys };
    var prev = null;
    try { prev = JSON.parse(lsGet(SCHEMA_KEY) || "null"); } catch (e) { /* 重写标记 */ }
    if (!prev || prev.version !== SCHEMA ||
        JSON.stringify(prev.keys) !== JSON.stringify(report.keys)) {
      lsSet(SCHEMA_KEY, JSON.stringify(marker));
    }
    return report;
  }

  /* ---- 真/演示标识机制 ----
     liveCapable=true 的功能仅在 live 模式为「真」，其余恒为演示/本地；
     后续模块接回真后端时只改此注册表，徽标与 featureState 自动跟随。 */
  var features = {
    employees: { liveCapable: true, label: "员工列表/创建/编辑" },
    chat: { liveCapable: true, label: "聊天" },
    history: { liveCapable: true, label: "聊天历史" },
    models: { liveCapable: true, label: "模型连接" },
    companies: { liveCapable: true, label: "空间" },
    budget: { liveCapable: true, label: "用量预算" },
    permissions: { liveCapable: true, label: "权限" },
    approvals: { liveCapable: true, label: "审批" },
    archive: { liveCapable: true, label: "归档/暂停/删除" },
    sessions: { liveCapable: true, label: "会话列表/搜索/导出" },
    attachments: { liveCapable: true, label: "附件上传" },
    mentions: { liveCapable: true, label: "@提及" },
    sharedThreads: { liveCapable: true, label: "共享话题" },
    skills: { liveCapable: true, label: "技能" },
    tools: { liveCapable: true, label: "工具" },
    apps: { liveCapable: true, label: "连接应用" },
    vault: { liveCapable: true, label: "保险库" },
    living: { liveCapable: true, label: "Living 状态" },
    tasks: { liveCapable: true, label: "任务" },
    memory: { liveCapable: true, label: "记忆" },
    files: { liveCapable: true, label: "文件" },
    computer: { liveCapable: true, label: "电脑执行" },
    notifications: { liveCapable: true, label: "通知" },
    voice: { liveCapable: true, label: "语音" },
    ops: { liveCapable: true, label: "设置运维" }
  };
  var mode = { live: false, reason: "init", standalone: !!window.__JARVIS_STANDALONE__ };
  // 沙箱/预览环境禁用 serviceWorker 时静默降级：本页从不注册 SW，
  // 仅防宿主或旧代码的 SW SecurityError 变成未处理弹窗；其他错误不吞。
  try {
    on(window, "unhandledrejection", function (ev) {
      var r = ev && ev.reason;
      var msg = String((r && (r.message || r.name)) || r || "");
      if (r && r.name === "SecurityError" && /serviceWorker|service worker|sandbox/i.test(msg)) {
        ev.preventDefault();
      }
    });
    void (navigator && navigator.serviceWorker);
  } catch (e) { /* 沙箱禁用 SW：降级为无 SW 运行，不弹错 */ }

  function renderModeBadge() {
    try {
      if (!document.body) return;
      document.body.dataset.mode = mode.live ? "live" : "prototype";
      document.body.dataset.jcMode = mode.live ? "live" : "demo";
      var hosts = [[".side-h", "jcModeBadge"], [".ph-h", "jcModeBadgeM"]];
      hosts.forEach(function (pair) {
        var host = document.querySelector(pair[0]);
        if (!host) return;
        var badge = document.getElementById(pair[1]);
        if (!badge) {
          badge = document.createElement("span");
          badge.id = pair[1];
          badge.setAttribute("role", "status");
          badge.style.cssText = "display:inline-flex;align-items:center;padding:2px 8px;" +
            "border-radius:99px;background:var(--surface-chip,#f3ead9);font-size:11px;" +
            "font-weight:650;color:var(--amber,#a65210);white-space:nowrap;flex:none;margin-top:6px";
          host.appendChild(badge);
        }
        badge.textContent = ""; badge.style.display = "none";
        badge.title = (mode.live ? "已接真实后端" : "演示/本地数据，未接真实后端") +
          "（" + mode.reason + (mode.standalone ? " · standalone 单文件" : "") + "）";
      });
    } catch (e) { /* 徽标失败不阻断页面 */ }
  }
  function setMode(live, reason) {
    mode.live = !!live;
    if (reason) mode.reason = String(reason);
    renderModeBadge();
    return mode;
  }
  function featureState(name) {
    var f = features[name];
    if (!f) return "unknown";
    return mode.live && f.liveCapable ? "live" : "demo";
  }

  function auditIds() {
    var seen = {}, dups = [];
    document.querySelectorAll("[id]").forEach(function (el) {
      if (seen[el.id]) { if (dups.indexOf(el.id) < 0) dups.push(el.id); }
      seen[el.id] = true;
    });
    return dups;
  }


  /* ===== F-05/F-06 治理注册表（2026-12-19）：点击分发 / 渲染钩子 /
     enhancer / data-act 动作。替代散落的 document click 监听、render*
     包装链、window.__enh 裸数组与 inline onclick。语义对齐原生：
     capture/bubble 分相、注册序执行、stopPropagation 停后续 handler
     （data-act 模拟 inline 于目标元素，停传播即不再到 document 监听）、
     stopImmediatePropagation 同样停剩余、单 handler
     异常隔离并 console.error（不吞）。 ===== */
  var clickHandlers = { capture: [], bubble: [] };
  function dispatchClick(phase, ev) {
    var list = clickHandlers[phase].slice();
    var immediate = false, stopped = false;
    var origStop = ev.stopPropagation;
    var origImmediate = ev.stopImmediatePropagation;
    ev.stopPropagation = function () {
      stopped = true;
      return origStop.call(ev);
    };
    ev.stopImmediatePropagation = function () {
      immediate = true;
      return origImmediate.call(ev);
    };
    try {
      for (var i = 0; i < list.length; i++) {
        if (immediate || stopped) break;
        if (!list[i].active) continue;
        try { list[i].fn.call(document, ev); }
        catch (e) { console.error("[JarvisClean.onClick]", e); }
      }
    } finally {
      ev.stopPropagation = origStop;
      ev.stopImmediatePropagation = origImmediate;
    }
  }
  function onClick(fn, capture) {
    var entry = { fn: fn, active: true };
    clickHandlers[capture ? "capture" : "bubble"].push(entry);
    return function off() { entry.active = false; };
  }
  document.addEventListener("click", function (ev) { dispatchClick("capture", ev); }, true);
  document.addEventListener("click", function (ev) { dispatchClick("bubble", ev); }, false);

  /* data-act 动作分发：替代 inline onclick。data-args 为 JSON 数组，
     "@this"/"@event"/"@dataset:<key>" 为占位符；嵌套 data-act 由内
     向外依次执行（对齐 inline onclick 冒泡），handler 返回 false
     等同 inline 的 preventDefault。注册为首个 bubble handler，
     对齐 inline handler 先于 document bubble 监听的原生次序。 */
  function resolveAction(name) {
    var parts = String(name).split("."), obj = window;
    for (var i = 0; i < parts.length; i++) {
      if (obj == null) return null;
      obj = obj[parts[i]];
    }
    return typeof obj === "function" ? obj : null;
  }
  function dispatchAction(ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var chain = [], el = t.closest("[data-act]");
    while (el) { chain.push(el); el = el.parentElement ? el.parentElement.closest("[data-act]") : null; }
    for (var i = 0; i < chain.length; i++) {
      var node = chain[i];
      var fn = resolveAction(node.getAttribute("data-act"));
      if (!fn) { console.error("[JarvisClean action] unknown:", node.getAttribute("data-act")); continue; }
      var args = [], raw = node.getAttribute("data-args");
      if (raw) {
        try { args = JSON.parse(raw); }
        catch (e) { console.error("[JarvisClean action] bad data-args:", raw, e); continue; }
      }
      args = args.map(function (a) {
        if (a === "@this") return node;
        if (a === "@event") return ev;
        if (typeof a === "string" && a.indexOf("@dataset:") === 0) return node.dataset[a.slice(9)];
        return a;
      });
      var r = fn.apply(node, args);
      if (r === false) ev.preventDefault();
      if (ev.cancelBubble) break;
    }
  }
  onClick(dispatchAction, false);

  /* render* 后置钩子：替代 window.renderPhone/renderComp/... 包装链。
     核心渲染函数在尾部调用 runRenderHooks(name, arg)，模块以
     afterRender(name, fn) 注册，注册序执行，异常隔离并上报。 */
  var renderHooks = {};
  function afterRender(name, fn) {
    (renderHooks[name] = renderHooks[name] || []).push(fn);
  }
  function runRenderHooks(name, arg) {
    (renderHooks[name] || []).slice().forEach(function (fn) {
      try { fn(arg); } catch (e) { console.error("[JarvisClean.afterRender:" + name + "]", e); }
    });
  }

  /* enhancer 注册表：替代 window.__enh 裸数组 + 包装 8 个函数触发。
     order 显式定序（enhanceModal 须先于 create syncState 等依赖），
     runEnhancers 以 rAF 合并同帧多次触发（对齐旧 cleanup 块语义）。 */
  var enhancers = [], enhQueued = false;
  function addEnhancer(fn, order) {
    enhancers.push({ fn: fn, order: order == null ? 50 : order });
    enhancers.sort(function (a, b) { return a.order - b.order; });
  }
  function runEnhancers() {
    if (enhQueued) return;
    enhQueued = true;
    requestAnimationFrame(function () {
      enhQueued = false;
      enhancers.slice().forEach(function (e) {
        try { e.fn(); } catch (err) { console.error("[JarvisClean.enhancer]", err); }
      });
    });
  }
  on(window, "resize", runEnhancers);
  if (document.readyState === "loading") {
    onReady(runEnhancers);
  }


  /* data-args 字符串参数编码：JSON + 属性实体转义，任意字符串安全
     进 data-args 属性（模板/拼接生成 HTML 时用）。 */
  function arg(v) {
    if (typeof v === "number" || typeof v === "boolean") return String(v);
    return JSON.stringify(v == null ? "" : String(v))
      .replace(/&/g, "&amp;").replace(/"/g, "&quot;");
  }


  /* ===== Rakazo 前端移植（2026-12-19，Hughes 五家前端移植令）=====
     来源：Rakazo commit 1cf4ae3349e602973d8212eb30edb941a26698b3，
     Apache License 2.0（上游 LICENSE / NOTICE；归属见仓库 NOTICE.md）。
     移植三件自包含逻辑，替换 JARVIS 手搓实现，保留 JARVIS 外观/吉祥物：
     ① textDirection ← packages/chat-ui/src/text-direction.ts
        （逻辑逐字，仅剥 TS 类型；气泡原无 dir，RTL 多数脚本被 LTR 排版）
     ② copyText ← packages/ui-web/src/copy-text.ts 的 writeClipboard /
        copyBySelection（剥 React useCopyText hook 与 Rakazo 桌面桥——
        JARVIS 无此桥；原两处裸 navigator.clipboard 在 http/file://
        无 Clipboard API 时静默失败甚至误报已复制）
     ③ tableCsv ← packages/chat-ui/src/table-utils.ts 的 tableToCsv /
        neutralizeFormula（原用量 CSV 手拼 join(",") 只转义 name 一列、
        无公式注入中和；cell 增加 String(value ?? "") 适配数字/布尔列，
        其余逐字。hast 提取/排序/列宽未移植：JARVIS 无 markdown 表格渲染）
     React 组件（chat-ui markdown.web / ui-web shadcn / page-kit /
     apps/mobile RN）不硬塞单文件，见移植报告「只学形态」清单。 */

  /* ① text-direction.ts：Hebrew, Arabic and the other right-to-left
     scripts, with their presentation forms. */
  var RTL_LETTER =
    /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF\u{10800}-\u{10FFF}\u{1E800}-\u{1EFFF}]/u;
  var FIRST_LETTER = /\p{L}/u;
  var LETTERS = /\p{L}/gu;
  var textDirection = {
    /* True when `text` contains at least one letter from a right-to-left script. */
    containsRtl: function (text) { return RTL_LETTER.test(text); },
    /* True when the first letter in `text` belongs to a right-to-left script. */
    isRtl: function (text) {
      var m = FIRST_LETTER.exec(text);
      return RTL_LETTER.test(m ? m[0] : "");
    },
    /* Direction for mixed-script text whose paragraph direction should
       follow its majority script. `dir="auto"` follows the first letter,
       so an Arabic sentence opening with a Latin label, number or URL is
       laid out LTR and its segments reorder. Majority RTL pins `rtl`;
       anything else keeps `auto`. Only letters vote. */
    majority: function (text) {
      var letters = String(text == null ? "" : text).match(LETTERS) || [];
      var rtl = letters.filter(function (letter) {
        return RTL_LETTER.test(letter);
      }).length;
      if (rtl === 0) return "auto";
      return rtl > letters.length - rtl ? "rtl" : "auto";
    },
    /* Reading direction of a table, from the first letter of its header
       row (falling back to the first body row that contains a letter). */
    table: function (headers, rows) {
      var headerText = headers.join(" ");
      if (FIRST_LETTER.test(headerText)) {
        return textDirection.isRtl(headerText) ? "rtl" : "ltr";
      }
      for (var i = 0; i < rows.length; i++) {
        var rowText = rows[i].join(" ");
        if (FIRST_LETTER.test(rowText)) {
          return textDirection.isRtl(rowText) ? "rtl" : "ltr";
        }
      }
      return "ltr";
    }
  };

  /* ② copy-text.ts：Copies by selecting the text in a hidden field,
     which works in the click that asked for it where the Clipboard API
     does not exist: a self-hosted server on plain http, for one. */
  function copyBySelection(text) {
    var active = document.activeElement instanceof HTMLElement
      ? document.activeElement : null;
    var field = document.createElement("textarea");
    field.value = text;
    field.readOnly = true;
    field.setAttribute("aria-hidden", "true");
    field.style.cssText =
      "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0";
    /* Next to the focused control, so a dialog's focus trap lets the
       selection happen. */
    (active && active.parentElement ? active.parentElement : document.body)
      .append(field);
    field.select();
    var copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (e) {
      copied = false;
    }
    field.remove();
    if (active) active.focus({ preventScroll: true });
    return copied;
  }
  /* Clipboard API first; selection fallback when it is missing or the
     document lost focus. `isCurrent` lets a superseded attempt drop its
     fallback instead of overwriting the newer copy. Resolves boolean. */
  function copyText(text, isCurrent) {
    var current = typeof isCurrent === "function"
      ? isCurrent : function () { return true; };
    if (!(navigator.clipboard && navigator.clipboard.writeText)) {
      return Promise.resolve(current() && copyBySelection(text));
    }
    var attempt;
    try {
      attempt = navigator.clipboard.writeText(text);
    } catch (e) {
      return Promise.resolve(current() && copyBySelection(text));
    }
    return attempt.then(function () { return true; }, function () {
      return current() && copyBySelection(text);
    });
  }

  /* ③ table-utils.ts：Leading = + - @ after any whitespace would be
     evaluated as a formula by spreadsheet apps; prefix a quote so
     exports stay inert. Plain numbers ("-12.5", "+4", "-3%") and a lone
     "-" placeholder are not formulas, so they pass through. */
  var FORMULA_PREFIX = /^\s*[=+\-@]/;
  var PLAIN_NUMBER = /^[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)%?$/;
  function neutralizeFormula(value) {
    return FORMULA_PREFIX.test(value) && value.trim() !== "-" &&
      !PLAIN_NUMBER.test(value.trim()) ? "'" + value : value;
  }
  function tableCsv(columns, rows) {
    var cell = function (value) {
      var safe = neutralizeFormula(String(value == null ? "" : value));
      return /[",\r\n]/.test(safe)
        ? '"' + safe.replace(/"/g, '""') + '"' : safe;
    };
    var line = function (cells) { return cells.map(cell).join(","); };
    return [line(columns)].concat(rows.map(function (row) {
      return line(columns.map(function (_, i) { return row[i]; }));
    })).join("\n");
  }

  /* ── OpenMausBot 移植组件逻辑（Apache-2.0）──────────────────────
     来源：OpenMausBot（github.com/milind-soni/OpenMausBot）commit
     a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11，LICENSE 为 Apache
     License 2.0，Copyright 2026 Milind Soni and OpenMausBot
     contributors；enterprise/ 目录未读未用（其为专有许可，禁区）。
     本节由上游 TypeScript 逐函数适配为本文件 JS（去类型、去 React
     hook 包装），算法与常量保持上游原值；JARVIS 外观/吉祥物不变。
     上游文件：src/lib/picker-placement.ts（锚点菜单定位）、
     src/lib/menu-keys.ts（菜单打字跳转）、src/lib/bottom-follow.ts
     （聊天贴底跟随，React 的 useBottomFollowResize 未移植——本页
     全量重渲无独立 transcript 节点可观察，改由重渲前后捕获跟随态）、
     src/lib/bot-unread.ts（未读计数/标题徽标）。
     许可证全文见仓库 NOTICE.md 的 OpenMausBot 条目。 */

  /* picker-placement：锚点菜单定位——按锚点所在半屏选左右对齐边、
     下方放不下且上方更宽敞时翻到上方、宽高钳进视口并给 maxHeight。 */
  var PICKER_GAP = 6;
  var PICKER_MARGIN = 8;
  var PICKER_MAX_HEIGHT = 480;
  function pickerPlacement(anchor, menu, viewport, locked, tallest) {
    if (tallest == null) tallest = PICKER_MAX_HEIGHT;
    var edge = (locked && locked.edge) ||
      ((anchor.left + anchor.right) / 2 > viewport.width / 2 ? "right" : "left");
    var width = Math.max(0, Math.min(menu.width, viewport.width - PICKER_MARGIN * 2));
    var wanted = edge === "right" ? anchor.right - width : anchor.left;
    var left = Math.min(Math.max(wanted, PICKER_MARGIN),
      Math.max(PICKER_MARGIN, viewport.width - width - PICKER_MARGIN));
    var below = viewport.height - anchor.bottom - PICKER_GAP - PICKER_MARGIN;
    var above = anchor.top - PICKER_GAP - PICKER_MARGIN;
    var vertical = (locked && locked.vertical) ||
      (menu.height <= below || below >= above ? "below" : "above");
    var maxHeight = Math.max(0, Math.min(tallest, vertical === "below" ? below : above));
    var origin = (vertical === "below" ? "top" : "bottom") + " " + edge;
    return vertical === "below"
      ? { vertical: vertical, edge: edge, left: left, width: width,
          top: anchor.bottom + PICKER_GAP, maxHeight: maxHeight, origin: origin }
      : { vertical: vertical, edge: edge, left: left, width: width,
          bottom: viewport.height - anchor.top + PICKER_GAP,
          maxHeight: maxHeight, origin: origin };
  }

  /* menu-keys：菜单打开时打字跳转——500ms 内连打拼词、停顿后重起；
     同一字母连打则在以该字母开头的行间循环。 */
  var TYPEAHEAD_RESET_MS = 500;
  function typeaheadText(previous, key, at) {
    return { text: previous && at - previous.at < TYPEAHEAD_RESET_MS
      ? previous.text + key : key, at: at };
  }
  function typeaheadMatch(labels, focused, text) {
    var typed = text.toLowerCase();
    var sameLetter = typed.split("").every(function (letter) { return letter === typed[0]; });
    var prefix = sameLetter ? typed.slice(0, 1) : typed;
    var from = sameLetter ? focused + 1 : Math.max(focused, 0);
    for (var step = 0; step < labels.length; step++) {
      var index = (from + step) % labels.length;
      if (labels[index].trim().toLowerCase().indexOf(prefix) === 0) return index;
    }
    return null;
  }
  function isTypeaheadKey(event) {
    return event.key.length === 1 && event.key !== " " &&
      !event.ctrlKey && !event.metaKey && !event.altKey;
  }

  /* bottom-follow：跟随中的聊天流随内容生长贴底——流式回复时平滑
     追赶（每帧闭合大部分间隙），读者一接管滚动立即停追；间隙超过
     视口 3/4 直接落底，不做长滑行。 */
  var BOTTOM_FOLLOW_THRESHOLD = 4;
  var chases = typeof WeakMap === "function" ? new WeakMap() : null;
  var CHASE_RATE = 40;
  var MAX_CHASE_FRAMES = 120;
  var SNAP_SHARE = 0.75;
  function devicePixel() {
    return 1 / (typeof window !== "undefined" && window.devicePixelRatio > 0
      ? window.devicePixelRatio : 1);
  }
  function bottomOf(scroller) {
    return Math.max(0, scroller.scrollHeight - scroller.clientHeight);
  }
  function haltBottomChase(scroller) {
    var active = scroller && chases && chases.get(scroller);
    if (!active) return;
    cancelAnimationFrame(active.raf);
    chases.delete(scroller);
  }
  function canChase(scroller) {
    return typeof requestAnimationFrame === "function" &&
      typeof scroller.scrollTop === "number" &&
      typeof scroller.clientHeight === "number" && scroller.clientHeight > 0;
  }
  function landBottom(scroller) {
    haltBottomChase(scroller);
    /* JARVIS 适配差异：.stream/.ph-stream 带 CSS scroll-behavior:smooth，
       不写 instant 时落底变动画、landed 判定与追赶都会失真。 */
    scroller.scrollTo({ top: scroller.scrollHeight, behavior: "instant" });
  }
  function chaseStep(scroller, chase, now) {
    var top = scroller.scrollTop;
    if (Math.abs(top - chase.seen) > 1) { chases.delete(scroller); return; }
    var target = bottomOf(scroller);
    var remaining = target - chase.pos;
    var pixel = devicePixel();
    if (remaining <= pixel / 2 || chase.frames >= MAX_CHASE_FRAMES ||
        remaining > scroller.clientHeight * SNAP_SHARE) return landBottom(scroller);
    var dt = Math.min(Math.max(now - chase.lastTime, 4), 64) / 1000;
    chase.lastTime = now;
    chase.frames += 1;
    chase.pos = Math.min(target,
      chase.pos + Math.max(remaining * (1 - Math.exp(-CHASE_RATE * dt)), pixel));
    scroller.scrollTop = chase.pos;
    var after = scroller.scrollTop;
    if (after === top || chase.pos >= target) return landBottom(scroller);
    chase.seen = after;
    chase.raf = requestAnimationFrame(function (time) { chaseStep(scroller, chase, time); });
  }
  function followBottomGrowth(scroller, following, smooth) {
    if (!following) { haltBottomChase(scroller); return false; }
    if (!smooth) { landBottom(scroller); return true; }
    if (!canChase(scroller)) {
      scroller.scrollTo({ top: scroller.scrollHeight, behavior: "smooth" });
      return true;
    }
    var active = chases.get(scroller);
    var gap = bottomOf(scroller) - (active ? active.pos : scroller.scrollTop);
    if (gap > scroller.clientHeight * SNAP_SHARE) { landBottom(scroller); return true; }
    if (active) active.frames = 0;
    if (gap <= devicePixel() / 2 || active) return true;
    var chase = { raf: 0, pos: scroller.scrollTop, seen: scroller.scrollTop,
      lastTime: performance.now(), frames: 0 };
    chases.set(scroller, chase);
    chase.raf = requestAnimationFrame(function (time) { chaseStep(scroller, chase, time); });
    return true;
  }
  /* JARVIS 接线胶水（非上游）：本页聊天全量重渲，重渲前捕获读者是否
     贴底（上游阈值）与所看员工，重渲后贴底者跟随、翻看历史者恢复
     原滚动位——替换旧无条件拽回底部的手搓。 */
  var followState = {};
  function captureFollow(scroller, key) {
    if (!scroller) return null;
    var prev = followState[key];
    var near = scroller.clientHeight > 0 &&
      scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight
        <= BOTTOM_FOLLOW_THRESHOLD;
    /* pending：上次贴底时流尚隐藏/无布局没落成，下次重渲重试，
       不能误判读者在翻历史而永久停在顶部。 */
    return { following: !prev || prev.sel !== key || near || prev.pending,
      scrollTop: scroller.scrollTop };
  }
  function restoreFollow(scroller, key, cap) {
    if (!scroller || !cap) return;
    if (cap.following) {
      followBottomGrowth(scroller, true);
      var landed = scroller.clientHeight > 0 &&
        scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight
          <= BOTTOM_FOLLOW_THRESHOLD;
      followState[key] = { sel: key, pending: !landed };
    } else {
      followState[key] = { sel: key, pending: false };
      haltBottomChase(scroller);
      scroller.scrollTo({ top: cap.scrollTop, behavior: "instant" });
    }
  }

  /* bot-unread：一位员工对未读总数的贡献——显示未读记 1，等待本人
     处理的事项（openAsks）更多时按事项数记；标题前缀计数 + 应用
     徽标（Badging API 缺失/拒绝时只改标题，不报错）。 */
  function botShowsUnread(bot) {
    if (!bot.tasks || !bot.tasks.length) return Boolean(bot.unread);
    return bot.tasks.some(function (task) {
      return Boolean(task.unread) && !task.routineRunId && task.archivedAt === undefined;
    });
  }
  function openAsksOf(bot) {
    return (bot.tasks || []).reduce(function (sum, task) {
      return sum + (task.openAsks || 0);
    }, 0);
  }
  function botUnreadCount(bot) {
    return Math.max(botShowsUnread(bot) ? 1 : 0, openAsksOf(bot));
  }
  var SHOWN_COUNT = /^\(\d+\) /;
  function titleWithUnread(title, count) {
    var own = title.replace(SHOWN_COUNT, "");
    return count > 0 ? "(" + count + ") " + own : own;
  }
  function showBrowserUnread(count) {
    document.title = titleWithUnread(document.title, count);
    var badge = count > 0
      ? (navigator.setAppBadge && navigator.setAppBadge(count))
      : (navigator.clearAppBadge && navigator.clearAppBadge());
    if (badge && badge.catch) badge.catch(function () {});
  }

  var ui = {
    pickerPlacement: pickerPlacement,
    PICKER_GAP: PICKER_GAP, PICKER_MARGIN: PICKER_MARGIN,
    PICKER_MAX_HEIGHT: PICKER_MAX_HEIGHT,
    typeaheadText: typeaheadText, typeaheadMatch: typeaheadMatch,
    isTypeaheadKey: isTypeaheadKey, TYPEAHEAD_RESET_MS: TYPEAHEAD_RESET_MS,
    followBottomGrowth: followBottomGrowth, haltBottomChase: haltBottomChase,
    BOTTOM_FOLLOW_THRESHOLD: BOTTOM_FOLLOW_THRESHOLD,
    captureFollow: captureFollow, restoreFollow: restoreFollow,
    botShowsUnread: botShowsUnread, openAsksOf: openAsksOf,
    botUnreadCount: botUnreadCount, titleWithUnread: titleWithUnread,
    showBrowserUnread: showBrowserUnread
  };

  var JC = {
    version: "clean-redo-m1-20261218",
    schemaVersion: SCHEMA,
    conflicts: conflicts,
    features: features,
    featureState: featureState,
    mode: function () { return { live: mode.live, reason: mode.reason, standalone: mode.standalone }; },
    setMode: setMode,
    renderModeBadge: renderModeBadge,
    auditIds: auditIds,
    store: {
      keys: Object.keys(KEYS),
      schemaKey: SCHEMA_KEY,
      migrationReport: report,
      get: lsGet,
      set: lsSet
    },
    onClick: onClick,
    on: on,
    onReady: onReady,
    ui: ui,
    arg: arg,
    textDirection: textDirection,
    copyText: copyText,
    tableCsv: tableCsv,
    afterRender: afterRender,
    runRenderHooks: runRenderHooks,
    addEnhancer: addEnhancer,
    runEnhancers: runEnhancers,
    register: function (name, obj) {
      if (name in JC) { conflicts.push("register refused overwrite: " + name); return JC[name]; }
      JC[name] = obj;
      return obj;
    }
  };
  window.JarvisClean = JC;

  migrateAll();
  onReady(renderModeBadge);
})();
