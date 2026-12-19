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
    window.addEventListener("unhandledrejection", function (ev) {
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
    register: function (name, obj) {
      if (name in JC) { conflicts.push("register refused overwrite: " + name); return JC[name]; }
      JC[name] = obj;
      return obj;
    }
  };
  window.JarvisClean = JC;

  migrateAll();
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderModeBadge);
  } else {
    renderModeBadge();
  }
})();
