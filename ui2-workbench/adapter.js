/* JARVIS 2.0 第1步前端适配层（单接缝）：
   页面代码（index.html）零 fetch、零后端路径字符串；全部网络请求、
   路径拼接、后端字段映射只在本文件。页面只调用 window.JarvisAdapter。
   模式：同源 http(s) 服务（根入口 / 与 /ui2 别名）自动接真实后端，
   ?live=0 显式关回原型；file:// 单文件保持原型，本文件不发任何请求。
   可选 ?api=http://127.0.0.1:端口 指定后端源（默认同源），供联调；
   只允许回环或同源地址，其余一律拒绝并横幅提示（防令牌发往任意主机）。
   凭证：local-session 令牌只存本文件闭包内存变量，永不写
   localStorage/sessionStorage/DOM/日志；刷新页面重新换取。
   唯一例外：幂等未确认键跨刷新持久化（只存哈希指纹+键+时间戳，
   绝不存正文/密钥/令牌，见下方幂等闭环注释）。
   失败一律抛 {code,message,status} 诚实错误，绝不编造回复或假成功。 */
(function () {
  "use strict";
  /* location 防护：非浏览器宿主（node mock_fetch harness）可能无
     location 全局，或只有 search/origin 的部分 stub（无 pathname/
     protocol/hostname）。缺失一律按「非网关服务」处理，绝不抛
     TypeError；浏览器内 location 恒完整，判定语义不变。 */
  var hasLocation = typeof location !== "undefined" && !!location;
  var qs = new URLSearchParams(hasLocation ? location.search || "" : "");
  /* OAuth 回跳形状（code|error，含缺 state 的坏回跳）也进 live：自定义
     Redirect URI 漏带 live=1 时回跳仍能在页内完成/诚实拒绝并 scrub，
     不把 code 留在原型页地址栏。 */
  var oauthReturn = !!(qs.get("code") || qs.get("error"));
  /* 同源服务自动 live：页面由网关以 http(s) 同源服务时默认接真实后端
     ——根入口 /（默认入口已切 ui2）与 /ui2 别名都算，不再要求用户记得
     带 ?live=1（Hughes 实测：同源打开仍显示未连后端、点击只走本地）。
     但任意 http(s) 主机不等于网关：单文件经预览/静态托管打开时同源
     根本没有后端，误判 live 会让建空间/建 Bot 全部 Failed to fetch
     （Hughes 2026-12-17 实拍）。故自动 live 只认：回环主机，或网关
     路径（/ 与 /ui2*）；单文件构建注入 __JARVIS_STANDALONE__ 时永不
     自动 live（原型本地全流程可用），显式 ?live=1 / ?api=回环仍可
     手动接真后端。file:// 保持原型；?live=0 显式关。 */
  var standalone = !!window.__JARVIS_STANDALONE__;
  var gatewayPath = hasLocation && (location.pathname === "/" ||
    location.pathname === "/ui2" ||
    (typeof location.pathname === "string" &&
      location.pathname.indexOf("/ui2/") === 0));
  var servedByGateway = !standalone && hasLocation &&
    (location.protocol === "http:" || location.protocol === "https:") &&
    (isLoopbackHost(location.hostname) || gatewayPath);
  /* standalone 单文件预览永不因 ?code/?error 回跳形状进 live:预览/
     静态托管同源无后端,误进 live 会让点击请求不存在的后端并弹
     打开失败(Hughes 2026-12-18 实拍)。真网关(非 standalone)回跳
     仍进 live 完成兑换;standalone 显式 ?live=1 仍可手动接真后端。 */
  if (standalone && oauthReturn) {
    try {
      var _u = new URL(location.href);
      ["code", "error", "state"].forEach(function (k) { _u.searchParams.delete(k); });
      history.replaceState(null, "", _u.pathname + _u.search + _u.hash);
    } catch (e) { /* file:// 等环境 scrub 失败不阻断原型 */ }
  }
  /* P0 调试残留门控(Hughes 2026-12-18):网关同源(正式安装版)不接受
     ?live=0 关回原型 Mock——原型只存在于 standalone 单文件预览/file://。
     正式版后端不可达时诚实报错(liveBanner),绝不降级假数据/演示回复。 */
  var live = (qs.get("live") === "0" || qs.get("live") === "false") &&
      !servedByGateway
    ? false
    : qs.get("live") === "1" || qs.get("live") === "true" ||
      (oauthReturn && !standalone) || servedByGateway;
  /* audit-frontend: ?api= 只允许回环/同源，否则拒绝并横幅，绝不把
     local-session 令牌发往任意主机。相对单斜杠路径视为同源。 */
  function isLoopbackHost(host) {
    host = String(host || "").toLowerCase().replace(/^\[|\]$/g, "").replace(/\.$/, "");
    if (host === "localhost" || host.slice(-10) === ".localhost" || host === "::1") return true;
    var m = /^127\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host);
    return !!m && m.slice(1).every(function (x) { return Number(x) <= 255; });
  }
  function resolveApiBase(raw) {
    raw = String(raw || "").trim();
    if (!raw) return { base: "", rejected: "" };
    if (raw.charAt(0) === "/" && raw.charAt(1) !== "/" && raw.indexOf("\\") < 0) {
      if (/[\s<>"'`]/.test(raw)) return { base: "", rejected: "相对路径含非法字符" };
      return { base: raw.replace(/\/+$/, ""), rejected: "" };
    }
    var u;
    try { u = new URL(raw); } catch (e) { return { base: "", rejected: "无法解析的地址" }; }
    var host = u.hostname || "";
    if ((u.protocol !== "http:" && u.protocol !== "https:") ||
        u.username || u.password || u.search || u.hash) {
      return { base: "", rejected: host || u.protocol };
    }
    var sameOrigin = false;
    try {
      sameOrigin = hasLocation && !!location.origin && location.origin !== "null" &&
        u.origin === location.origin;
    } catch (e) { /* location 不可用时只认回环 */ }
    if (sameOrigin || isLoopbackHost(host)) {
      return { base: (u.origin + u.pathname).replace(/\/+$/, ""), rejected: "" };
    }
    return { base: "", rejected: host || raw.slice(0, 80) };
  }
  function showApiRejectedBanner(host) {
    function render() {
      if (!document.body || document.getElementById("jarvis-api-rejected")) return;
      var bar = document.createElement("div");
      bar.id = "jarvis-api-rejected"; bar.setAttribute("role", "alert");
      bar.style.cssText = "position:fixed;left:50%;top:12px;transform:translateX(-50%);" +
        "z-index:9999;max-width:92vw;display:flex;gap:12px;align-items:center;" +
        "background:#7a1f1f;color:#fff;padding:10px 14px;border-radius:12px;" +
        "font-size:13px;line-height:1.5;box-shadow:0 8px 30px rgba(0,0,0,.35)";
      var tx = document.createElement("span");
      tx.textContent = "已拒绝不安全的 ?api= 参数（只允许本机回环或同源地址" +
        (host ? "，被拒绝：" + String(host).slice(0, 80) : "") + "），已改用同源后端。";
      var btn = document.createElement("button");
      btn.type = "button"; btn.textContent = "知道了";
      btn.style.cssText = "flex:none;background:transparent;border:1px solid " +
        "rgba(255,255,255,.6);color:#fff;border-radius:8px;padding:4px 10px;cursor:pointer";
      btn.onclick = function () { bar.remove(); };
      bar.appendChild(tx); bar.appendChild(btn); document.body.appendChild(bar);
    }
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", render);
    } else render();
  }
  var _api = resolveApiBase(qs.get("api") || "");
  var apiBase = _api.base;
  var apiRejected = _api.rejected; /* "" = 未拒绝；非空 = 被拒绝的主机/原因 */
  if (apiRejected) showApiRejectedBanner(apiRejected);

  var token = null;          /* 凭证：仅内存 */
  var sessionInfo = null;    /* principal / model_configured 等非凭证信息 */
  var jarvisBotId = null;    /* 后端预建JARVIS Bot 的不可变 ID（prebuilt） */

  function err(code, message, status) {
    var e = new Error(message);
    e.code = code; e.status = status || 0;
    return e;
  }
  /* ops 423/403 英文原始错误改中文友好提示（接管区/回放/操作台共用）：
     后端 message 是英文时按 code 映射，不把英文原样抛给 Hughes。 */
  var ZH_ERR_BY_CODE = {
    ops_locked: "操作台已锁定，先到设置里解锁操作台再接管或操作",
    not_owner: "只有 Hughes（Owner）能用操作台和接管功能",
    vault_locked: "保险库已锁定，先解锁再操作"
  };
  function errorText(e) {
    if (!e) return "未知错误";
    if (e.code && ZH_ERR_BY_CODE[e.code]) return ZH_ERR_BY_CODE[e.code];
    var msg = e.message || String(e);
    /* toast 只中文人话:后端中文 message 原样,纯英文细节不直弹 */
    if (!/[\u4e00-\u9fff]/.test(msg)) msg = "操作未成功，请重试；细节已记入控制台";
    return msg + (e.code ? "（" + e.code + "）" : "");
  }

  /* 后端错误信封：detail 可为 {code,message} / 字符串 / 数组（422 校验） */
  function parseError(status, bodyText) {
    var code = "http_" + status, message = "后端返回 HTTP " + status;
    var currentUpdatedAt = "";
    var existingCompanyId = "";
    try {
      var body = JSON.parse(bodyText);
      var d = body && body.detail;
      if (d && typeof d === "object" && !Array.isArray(d)) {
        /* D 线信封 detail={error:{code,message}}；旧面 detail={code,message} */
        var inner = (d.error && typeof d.error === "object") ? d.error : d;
        if (inner.code) code = String(inner.code);
        if (inner.message) message = String(inner.message);
        /* 409 version_conflict 带 current_updated_at：保留给调用方
           明示冲突（刷新后再改），不丢弃、不自动覆盖。 */
        if (inner.current_updated_at) {
          currentUpdatedAt = String(inner.current_updated_at);
        }
      } else if (typeof d === "string" && d) {
        message = d;
      } else if (Array.isArray(d) && d.length) {
        code = "validation_error";
        message = d.map(function (x) { return (x && x.msg) || ""; }).filter(Boolean).join("；") || message;
      } else if (body && body.message) {
        message = String(body.message);
      }
      /* 形状⑤ {error:"<code>",detail:"..."}:error 字符串即 code */
      if (body && typeof body.error === "string" && body.error) code = body.error;
      /* 网关 structured_error_body 把 code/message 摊到顶层 */
      if (body && body.code) code = String(body.code);
      if (body && body.current_updated_at) currentUpdatedAt = String(body.current_updated_at);
      if (body && body.existing_company_id) existingCompanyId = String(body.existing_company_id);
      if (body && body.message && typeof d !== "string") message = String(body.message);
    } catch (ignore) { /* 非 JSON 错误体：保留 HTTP 状态文案 */ }
    var e = err(code, message, status);
    if (currentUpdatedAt) e.currentUpdatedAt = currentUpdatedAt;
    if (existingCompanyId) e.existingCompanyId = existingCompanyId;
    return e;
  }

  /* ===== 前端幂等闭环（Idempotency-Key） =====
     后端已落库回放：同键同指纹回放首次结果、同键异指纹 409
     idempotency_key_reuse、并发同键后到者 409 idempotency_in_progress、
     执行抛错删 claim 可同键重试。此前 adapter 不生成键，双击/重试
     等于无键重复提交，可能重复创建。定版语义：
     - 创建类提交（POST 写路径，见 idempotencyEligible 排除只读类）
       由 adapter 生成 Idempotency-Key 随请求头发送；
     - 同一次提交的在途双击只发一请求、共享同一结果（后端并发
       同键只会 409，不合并在途双击用户会看到假失败）；
     - 失败（网络/超时/5xx/响应丢失）保留同键，同内容重试复用
       同键：若首次其实已落库，后端回放原结果，不建第二份；
     - 成功后清键：下一次提交（含同内容）是新提交、换新键；
     - 不同提交（路径/内容不同）指纹不同、键不同，互不干扰；
     - 调用方可传 opts.submissionId 显式区分「同内容但确是两次
       提交」，或 opts.idempotencyKey 指定键，opts.idempotency=false
       显式退出。指纹只存双哈希+长度，不留正文（含密钥类字段）。
     跨刷新持久化（2026-12-18）：失败留键若只活页面内存，首次已
     落库但响应丢失、用户刷新/重开再提交会换新键建第二份（员工/
     records 类无同名兜底）。故未确认提交写前落 localStorage：
     选 localStorage 而非 sessionStorage——刷新两者都存活，但
     sessionStorage 随标签关闭/浏览器崩溃/移动端杀标签而丢，正是
     「响应丢失后重开再提交」场景；localStorage 同源隔离、跨标签
     存活。风险 bounding：只存哈希指纹+键+时间戳（绝不存正文/
     密钥/令牌）、TTL 24h、上限 50 条最旧淘汰、成功即清。写前
     落盘（write-ahead）而非失败回调才写：在途时刷新/崩溃同样
     留键。原型模式（live=false）零触碰存储，持久化只在 live
     写路径内懒触发；存储不可用/配额满静默降级纯内存语义，
     绝不阻断提交。键名 jarvis- 前缀，用户删本机数据一并清除。 */
  var idemSeq = 0;
  var idemSubmissions = {};   /* fingerprint -> {key, promise, born} */
  var IDEM_MAX_ENTRIES = 200;
  var IDEM_STORE_KEY = "jarvis-idem-pending-v1";
  var IDEM_TTL_MS = 24 * 60 * 60 * 1000;
  var IDEM_PERSIST_MAX = 50;
  var IDEM_FP_RE = /^[0-9a-z]{1,16}\.[0-9a-z]{1,16}\.\d{1,12}$/;
  var IDEM_KEY_RE = /^ui2-[0-9A-Za-z-]{8,180}$/;
  function newIdempotencyKey() {
    try {
      if (typeof crypto !== "undefined" && crypto.randomUUID) {
        return "ui2-" + crypto.randomUUID();
      }
      if (typeof crypto !== "undefined" && crypto.getRandomValues) {
        var buf = new Uint8Array(16);
        crypto.getRandomValues(buf);
        return "ui2-" + Array.prototype.map.call(buf, function (b) {
          return ("0" + b.toString(16)).slice(-2);
        }).join("");
      }
    } catch (e) { /* 落到计数+随机兜底 */ }
    idemSeq += 1;
    return "ui2-" + Date.now().toString(36) + "-" + idemSeq.toString(36) +
      "-" + Math.floor(Math.random() * 0xffffffff).toString(36);
  }
  function canonicalJson(v) {
    if (v === null || v === undefined) return "null";
    if (Array.isArray(v)) {
      return "[" + v.map(canonicalJson).join(",") + "]";
    }
    if (typeof v === "object") {
      var keys = Object.keys(v).filter(function (k) {
        return v[k] !== undefined;
      }).sort();
      return "{" + keys.map(function (k) {
        return JSON.stringify(k) + ":" + canonicalJson(v[k]);
      }).join(",") + "}";
    }
    return JSON.stringify(v);
  }
  function hash53(str, seed) {   /* cyrb53 */
    var h1 = 0xdeadbeef ^ seed, h2 = 0x41c6ce57 ^ seed;
    for (var i = 0, ch; i < str.length; i++) {
      ch = str.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^
      Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^
      Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return 4294967296 * (2097151 & h2) + (h1 >>> 0);
  }
  function submissionFingerprint(method, path, body, formData, submissionId) {
    var bodyPart;
    if (formData && body && typeof body.forEach === "function") {
      var parts = [];
      body.forEach(function (val, k) {
        parts.push(k + "=" + (val && typeof val === "object"
          ? [val.name || "", val.size || "", val.lastModified || "",
             val.type || ""].join(":")
          : String(val)));
      });
      bodyPart = parts.join("&");
    } else {
      bodyPart = canonicalJson(body === undefined ? null : body);
    }
    var raw = method + "\n" + path + "\n" +
      (submissionId ? String(submissionId) : "") + "\n" + bodyPart;
    return hash53(raw, 0).toString(36) + "." +
      hash53(raw, 97).toString(36) + "." + raw.length;
  }
  function pruneIdemSubmissions() {
    var keys = Object.keys(idemSubmissions);
    if (keys.length <= IDEM_MAX_ENTRIES) return;
    keys.sort(function (a, b) {
      return idemSubmissions[a].born - idemSubmissions[b].born;
    });
    for (var i = 0; i < keys.length &&
         Object.keys(idemSubmissions).length > IDEM_MAX_ENTRIES; i++) {
      if (!idemSubmissions[keys[i]].promise) delete idemSubmissions[keys[i]];
    }
  }
  /* ---- 未确认键跨刷新持久化（localStorage，只存指纹+键+时间戳） ---- */
  function idemStorage() {
    if (!live) return null;   /* 原型模式零触碰存储 */
    try {
      var s = (typeof localStorage !== "undefined") ? localStorage : null;
      return (s && typeof s.getItem === "function" &&
              typeof s.setItem === "function" &&
              typeof s.removeItem === "function") ? s : null;
    } catch (e) { return null; }   /* 隐私模式访问即抛：降级纯内存 */
  }
  function idemPersistedPrune(map) {
    var fps = Object.keys(map);
    if (fps.length <= IDEM_PERSIST_MAX) return false;
    fps.sort(function (a, b) {
      return (map[a].t - map[b].t) || (a < b ? -1 : 1);
    });
    for (var i = 0; fps.length - i > IDEM_PERSIST_MAX; i++) {
      delete map[fps[i]];   /* 上限淘汰：最旧未确认条目先走 */
    }
    return true;
  }
  function idemPersistedSave(map) {
    var s = idemStorage();
    if (!s) return;
    idemPersistedPrune(map);
    try {
      if (!Object.keys(map).length) s.removeItem(IDEM_STORE_KEY);
      else s.setItem(IDEM_STORE_KEY,
                     JSON.stringify({ v: 1, entries: map }));
    } catch (e) {
      /* 配额满：淘汰最旧一半再试一次，仍失败静默降级纯内存 */
      try {
        var fps = Object.keys(map).sort(function (a, b) {
          return map[a].t - map[b].t;
        });
        for (var i = 0; i < Math.ceil(fps.length / 2); i++) {
          delete map[fps[i]];
        }
        if (!Object.keys(map).length) s.removeItem(IDEM_STORE_KEY);
        else s.setItem(IDEM_STORE_KEY,
                       JSON.stringify({ v: 1, entries: map }));
      } catch (ignore) { /* 存储不可用不阻断提交 */ }
    }
  }
  /* 读回并自愈：整表损坏（解析失败/形状不对）删键重来；单条非法
     （指纹/键形状、时间戳未来或超 TTL）丢弃并回写清洗版。每次
     现读现写（不缓存），另一标签刚落的条目本标签也能读到。 */
  function idemPersistedLoad() {
    var s = idemStorage();
    if (!s) return null;
    var raw;
    try { raw = s.getItem(IDEM_STORE_KEY); } catch (e) { return null; }
    if (raw === null || raw === undefined || raw === "") return {};
    var parsed;
    try { parsed = JSON.parse(raw); } catch (e) { parsed = null; }
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed) ||
        parsed.v !== 1 || !parsed.entries ||
        typeof parsed.entries !== "object" ||
        Array.isArray(parsed.entries)) {
      try { s.removeItem(IDEM_STORE_KEY); } catch (ignore) {}
      return {};
    }
    var now = Date.now(), out = {}, dirty = false;
    Object.keys(parsed.entries).forEach(function (fp) {
      var e = parsed.entries[fp];
      if (!IDEM_FP_RE.test(fp) || !e || typeof e !== "object" ||
          typeof e.k !== "string" || !IDEM_KEY_RE.test(e.k) ||
          typeof e.t !== "number" || !isFinite(e.t) ||
          e.t > now + 300000 || now - e.t > IDEM_TTL_MS) {
        dirty = true;   /* 非法/过期条目丢弃（TTL 清理） */
        return;
      }
      out[fp] = { k: e.k, t: e.t };
    });
    if (idemPersistedPrune(out)) dirty = true;
    if (dirty) idemPersistedSave(out);
    return out;
  }
  function idemPersistedLookup(fingerprint) {
    var map = idemPersistedLoad();
    var e = map && map[fingerprint];
    return e ? e.k : null;
  }
  /* 写前落盘：发出前先记指纹->键，成功清、失败/刷新/崩溃留。
     每次尝试刷新时间戳，TTL 自最后一次尝试起算。调用方显式键
     非 ui2- 形状不落盘（不持久化外来字符串），且清掉同指纹旧
     条目——显式换键即声明新提交，旧未确认键不得再被自动复用。 */
  function idemPersist(fingerprint, key) {
    var map = idemPersistedLoad();
    if (!map) return;
    if (!IDEM_KEY_RE.test(String(key || ""))) {
      if (map[fingerprint]) {
        delete map[fingerprint];
        idemPersistedSave(map);
      }
      return;
    }
    map[fingerprint] = { k: String(key), t: Date.now() };
    idemPersistedSave(map);
  }
  /* 成功清除：仅当存的正是本次键才删，防误删另一标签同指纹的
     新条目。 */
  function idemClearPersisted(fingerprint, key) {
    var map = idemPersistedLoad();
    if (map && map[fingerprint] && map[fingerprint].k === key) {
      delete map[fingerprint];
      idemPersistedSave(map);
    }
  }
  function cloneJsonData(d) {
    if (!d || typeof d !== "object") return d;
    try { return JSON.parse(JSON.stringify(d)); } catch (e) { return d; }
  }
  /* run(key) 真正发请求。在途同指纹直接共享结果（双击只发一请求）；
     成功清条目+持久化（下次新键）；失败只清 promise、内存与
     localStorage 双留键供同内容重试（跨刷新复用同键后端回放）。 */
  function idempotentSubmit(fingerprint, explicitKey, run) {
    var entry = idemSubmissions[fingerprint];
    if (entry && entry.promise) {
      return entry.promise.then(cloneJsonData);
    }
    if (!entry) {
      /* 内存无条目（新页面/刷新后）：先查持久化未确认键，同内容
         重试复用旧键；显式键优先，不读旧条目。 */
      var restored = explicitKey ? null
        : idemPersistedLookup(fingerprint);
      entry = { key: explicitKey || restored || newIdempotencyKey(),
                promise: null, born: ++idemSeq };
      idemSubmissions[fingerprint] = entry;
      pruneIdemSubmissions();
    } else if (explicitKey && explicitKey !== entry.key) {
      entry.key = explicitKey;   /* 调用方显式换键 = 声明新提交 */
    }
    idemPersist(fingerprint, entry.key);   /* 写前落盘，再发请求 */
    var p;
    try { p = Promise.resolve(run(entry.key)); }
    catch (e) { p = Promise.reject(e); }
    entry.promise = p;
    p.then(function () {
      if (idemSubmissions[fingerprint] === entry) {
        delete idemSubmissions[fingerprint];
      }
      idemClearPersisted(fingerprint, entry.key);
    }, function () {
      if (entry.promise === p) entry.promise = null;
      /* 失败保留持久化条目（时间戳已在写前刷新），刷新后同键重试 */
    });
    return p;
  }
  /* 创建类提交判定：POST 写路径默认带键；只读类 POST（校验/搜索/
     发现/测试/预览）、聊天（已有 client_request_id 幂等）、鉴权
     换令牌不带键。PUT/PATCH 为 upsert/更新语义、DELETE 天然幂等，
     不在此列。后端未接幂等的端点忽略该请求头，行为不变。 */
  function idempotencyEligible(method, path, opts) {
    if (opts && opts.idempotency === false) return false;
    if (method !== "POST") return false;
    var p = String(path || "").split("?")[0];
    if (p.indexOf("/v1/auth/") === 0 || p.indexOf("/v1/chat") === 0) return false;
    if (/\/(check|search|discover|test|query|preview|validate|verify)$/.test(p)) {
      return false;
    }
    return true;
  }

  /* 超时 + 外部取消信号（opts.signal，页面「取消」按钮）合并为一个
     AbortController：外部取消抛 code=cancelled，与超时 timeout 严格区分。
     计时器不在响应头到达时清除——调用方读完响应体后调
     resp.__jarvisDone() 清除，响应体停滞同样受超时/取消约束。 */
  function rawFetch(path, opts, timeoutMs) {
    opts = opts || {};
    var headers = { "Accept": "application/json" };
    if (opts.body !== undefined && !opts.formData) headers["Content-Type"] = "application/json";
    if (token && !opts.noAuth) headers["Authorization"] = "Bearer " + token;
    if (opts.idempotencyKey) headers["Idempotency-Key"] = String(opts.idempotencyKey);
    var ctl = null, timer = null, timedOut = false;
    var ext = opts.signal || null;
    if (ext && ext.aborted) return Promise.reject(err("cancelled", "已取消"));
    if (typeof AbortController !== "undefined" && (timeoutMs || ext)) {
      ctl = new AbortController();
      if (timeoutMs) timer = setTimeout(function () { timedOut = true; ctl.abort(); }, timeoutMs);
      if (ext) ext.addEventListener("abort", function () { ctl.abort(); }, { once: true });
    }
    function done() { if (timer) { clearTimeout(timer); timer = null; } }
    function mapAbort(e) {
      done();
      if (ext && ext.aborted && !timedOut) throw err("cancelled", "已取消");
      if (e && e.name === "AbortError") throw err("timeout", "请求后端超时（" + Math.round(timeoutMs / 1000) + " 秒无响应）");
      throw err("network_unreachable", "连不上后端（" + (apiBase || (hasLocation ? location.origin : "")) + "）：" + ((e && e.message) || e));
    }
    return fetch(apiBase + path, {
      method: opts.method || "GET",
      headers: headers,
      body: opts.formData ? opts.body : (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
      signal: ctl ? ctl.signal : undefined,
      credentials: "same-origin"
    }).then(function (resp) {
      resp.__jarvisDone = done;
      resp.__jarvisMapAbort = mapAbort;
      return resp;
    }, mapAbort);
  }
  /* 读响应体并在读完/失败后清计时器；读体期 abort 同样映射 cancelled/timeout。 */
  function readText(resp) {
    return resp.text().then(function (text) {
      if (resp.__jarvisDone) resp.__jarvisDone();
      return text;
    }, function (e) {
      if (resp.__jarvisMapAbort) resp.__jarvisMapAbort(e);
      throw e;
    });
  }

  /* ① 本地会话：回环静默换令牌（无账号/注册/登录屏）。
     非回环来源后端返回 403 LOCAL_SESSION_LOCAL_ONLY，诚实上抛。 */
  function connect(opts) {
    opts = opts || {};
    return rawFetch("/v1/auth/local-session",
      { method: "POST", body: { client: "web" }, noAuth: true, signal: opts.signal },
      opts.timeoutMs || 15000)
      .then(function (resp) {
        return readText(resp).then(function (text) {
          if (!resp.ok) throw parseError(resp.status, text);
          var data;
          try { data = JSON.parse(text); } catch (e) { throw err("bad_response", "后端会话响应不是合法 JSON"); }
          if (!data || !data.access_token) throw err("bad_response", "后端会话响应缺少访问令牌");
          token = String(data.access_token); /* 只进内存变量 */
          sessionInfo = {
            principal: data.principal || null,
            displayName: data.display_name || null,
            modelConfigured: !!data.model_configured,
            needsModelSetup: !!data.needs_model_setup,
            expiresIn: data.expires_in || null
          };
          return sessionInfo;
        });
      });
  }

  /* 带鉴权 JSON 请求；令牌过期（401）时重新换本地会话并重试一次
     （401 重试复用同一 Idempotency-Key，不产生第二份）。创建类
     POST 经 idempotentSubmit：双击合并、失败留键、成功换新键。 */
  function request(path, opts) {
    opts = opts || {};
    var method = String(opts.method || "GET").toUpperCase();
    function execute(idempotencyKey) {
      var o = opts;
      if (idempotencyKey) {
        o = Object.assign({}, opts, { idempotencyKey: idempotencyKey });
      }
      function once() {
        return rawFetch(path, o, o.timeoutMs || 15000).then(function (resp) {
          return readText(resp).then(function (text) {
            if (!resp.ok) throw parseError(resp.status, text);
            if (!text) return {};
            try { return JSON.parse(text); }
            catch (e) { throw err("bad_response", "后端响应不是合法 JSON（" + path + "）"); }
          });
        });
      }
      if (!token) return connect({ signal: o.signal }).then(once);
      return once().catch(function (e) {
        if (e && e.status === 401 && !(o.signal && o.signal.aborted)) {
          token = null; return connect({ signal: o.signal }).then(once);
        }
        throw e;
      });
    }
    if (!idempotencyEligible(method, path, opts)) return execute(null);
    if (opts.signal && opts.signal.aborted) {
      return Promise.reject(err("cancelled", "已取消"));
    }
    var fingerprint = submissionFingerprint(
      method, path, opts.body, opts.formData, opts.submissionId);
    return idempotentSubmit(fingerprint, opts.idempotencyKey, execute);
  }

  /* ---- 字段映射（后端 DTO ⇄ 页面员工形状，只在本文件改名） ---- */
  var AVATAR_ID_RE = /^jarvis-family-(0[0-9]|1[0-4])$/;
  function defaultAvatarId(bot) {
    /* 无头像回落家族默认款（不显字母）：chief/预建贾维斯→00 本体，
       普通 Bot 按 id 确定性落 01..14，与后端 default_avatar_id 同算法。 */
    var cfg = (bot && bot.advanced_config) || {};
    var identity = cfg.identity || {};
    if (identity.collaboration_role === "chief" || identity.is_chief ||
        String((bot && bot.name) || "").trim() === "贾维斯") {
      return "jarvis-family-00";
    }
    var seed = String((bot && bot.id) || ""), digest = 0;
    for (var i = 0; i < seed.length; i++) {
      digest = ((digest * 31 + seed.charCodeAt(i)) >>> 0);
    }
    var n = digest % 14 + 1;
    return "jarvis-family-" + (n < 10 ? "0" : "") + n;
  }
  function mapBot(bot) {
    if (!bot || !bot.id) return null;
    var avatarId = (typeof bot.avatar_id === "string" && AVATAR_ID_RE.test(bot.avatar_id))
      ? bot.avatar_id : defaultAvatarId(bot);
    var paused = bot.paused === true || bot.paused === 1;
    var status = paused ? "paused"
      : (typeof bot.status === "string" && bot.status ? bot.status : "offline");
    /* 无真实事件源时不冒充待命：offline 为诚实态，真实聊天成功后页面再置 idle */
    return {
      id: String(bot.id),
      name: String(bot.name || "未命名员工"),
      role: String(bot.job || "专员"),
      desc: String(bot.sentence || bot.idea || bot.direction || bot.job || ""),
      dept: String(bot.department || "未分部门"),
      avatar_id: avatarId,               /* 00 本体保留；缺失/非法 → 家族默认款，绝不字母占位 */
      custom_avatar: null,               /* 自定义头像文件面需带鉴权读取，本步未接，不假装 */
      parentAgentId: bot.parent_agent_id ? String(bot.parent_agent_id) : "jarvis",
      model: bot.model_id ? String(bot.model_id) : "继承全局默认",
      backupModel: bot.fallback_model_id ? String(bot.fallback_model_id) : "继承全局默认",
      /* Memory Scope / Provider ID：后端未回字段时留空，页面诚实显示「后端未提供」，不冒充默认值 */
      memoryScope: ["private", "department", "space", "company", "global"].indexOf(bot.memory_scope) >= 0 ? bot.memory_scope : "",
      advancedConfig: (bot.advanced_config && typeof bot.advanced_config === "object") ? bot.advanced_config : null,
      providerId: bot.provider_id ? String(bot.provider_id) : "",
      skills: Array.isArray(bot.tools) && bot.tools.length ? bot.tools.join("、") : "未设置（后端未提供）",
      toolPerm: "见员工详情权限区（live 真数据）",
      permProfile: "加载中（权限中心）",
      approval: "加载中（权限中心）",
      perm: "加载中（权限中心）",
      paused: paused,
      createdAt: bot.created_at ? String(bot.created_at) : "",
      /* 跨设备乐观并发版本：编辑保存时回传 expected_updated_at，
         另一端先改过后端回 409 version_conflict，不静默覆盖。 */
      updatedAt: bot.updated_at ? String(bot.updated_at) : "",
      personality: bot.personality ? String(bot.personality) : "",
      archived: bot.archived === true || bot.archived === 1,
      archivedAt: bot.archived_at ? String(bot.archived_at) : "",
      status: status,
      companyId: bot.company_id ? String(bot.company_id) : "",
      spaceId: bot.space_id ? String(bot.space_id) : "",
      sessionId: "workbench-" + String(bot.id),
      prebuilt: bot.prebuilt === true,
      lastMessage: (bot.last_message && bot.last_message.text) ? {
        role: String(bot.last_message.role || ""),
        text: String(bot.last_message.text),
        createdAt: Number(bot.last_message.created_at || 0)
      } : null
    };
  }

  /* 页面模型下拉是带来源标注的显示串；落库只写真实 model_id：
     「API Key·供应商 · model_id」取 model_id；继承全局默认/订阅原型示例 → 空（不把示例写进后端）。 */
  function extractModelId(display) {
    var v = String(display || "").trim();
    if (!v || v === "继承全局默认" || v.indexOf("原型示例") >= 0) return "";
    if (v.indexOf("API Key·") === 0) {
      var parts = v.split(" · ");
      return parts.length > 1 ? parts[parts.length - 1].trim() : "";
    }
    if (/^[A-Za-z0-9][A-Za-z0-9._:\/-]*$/.test(v)) return v;
    return "";
  }

  /* ② 员工列表：GET /v1/workbench/bots?include_archived=true → {bots,count,archived_count}
     预建JARVIS Bot（prebuilt）不是员工：单独记 ID 供聊天会话用，不进列表。
     W3：已归档员工单独分流（默认列表/组织图隐藏，组织页「已归档」区可恢复）。 */
  function listEmployees(spaceId) {
    var path = "/v1/workbench/bots?include_archived=true" +
      (spaceId ? "&space_id=" + encodeURIComponent(spaceId) : "");
    return request(path).then(function (data) {
      var bots = (data && Array.isArray(data.bots)) ? data.bots : [];
      var employees = [], archived = [];
      bots.forEach(function (bot) {
        var e = mapBot(bot);
        if (!e) return;
        if (e.prebuilt) { jarvisBotId = e.id; return; }
        if (e.archived) archived.push(e); else employees.push(e);
      });
      return { employees: employees, archived: archived, jarvisBotId: jarvisBotId,
               count: employees.length, archivedCount: archived.length };
    });
  }

  /* W3 编辑资料真写：PATCH /v1/workbench/bots/{id}（名称/职责/部门/
     头像/上级/记忆范围/备用模型，校验口径与创建一致）。
     一句话职责落 idea（mapBot desc 读回同字段）；provider_id 创建后
     不可改（表单只读），此处不发送。模型绑定走 Model Hub 绑定接口。 */
  function updateEmployee(agentId, form) {
    var scope = ["private", "department", "space", "company", "global"].indexOf(form.memoryScope) >= 0 ? form.memoryScope : "private";
    var body = {
      name: String(form.name || ""),
      job: String(form.role || ""),
      idea: String(form.desc || ""),
      department: String(form.dept || ""),
      avatar_id: form.avatar_id || null,
      parent_agent_id: (form.parentAgentId && form.parentAgentId !== "jarvis") ? String(form.parentAgentId) : null,
      memory_scope: scope,
      fallback_model_id: extractModelId(form.backupModel)
    };
    if (Object.prototype.hasOwnProperty.call(form, "companyId")) {
      body.company_id = form.companyId || null;
      body.space_id = form.spaceId || null;
    }
    if (form.advancedConfig) {
      body.advanced_config = form.advancedConfig;
      body.provider_id = (form.advancedConfig.model_memory &&
        form.advancedConfig.model_memory.provider_id) || null;
    }
    /* 跨设备冲突：带上打开编辑时读到的 updated_at；期间另一台
       设备改过，后端 409 version_conflict 原样透传（含
       current_updated_at），调用方明示冲突、绝不自动覆盖重试。 */
    var expected = form.expectedUpdatedAt || form.updatedAt;
    if (expected) body.expected_updated_at = String(expected);
    return request("/v1/workbench/bots/" + enc(agentId), { method: "PATCH", body: body })
      .then(function (data) {
        var e = mapBot(data && data.bot);
        if (!e) throw err("bad_response", "后端保存响应缺少员工记录");
        e.demotedLeads = (data && data.demoted_leads) || [];
        return e;
      });
  }

  /* W3 软归档/恢复真接口：归档须 confirm + 数据保留语义（后端校验），
     聊天/记忆/绑定不删；恢复原样回列表。 */
  function archiveEmployee(agentId) {
    return request("/v1/workbench/bots/" + enc(agentId) + "/archive",
      { method: "POST", body: { confirm: true, data_handling: "retain" } })
      .then(function (data) {
        var e = mapBot(data && data.bot);
        if (!e) throw err("bad_response", "后端归档响应缺少员工记录");
        return e;
      });
  }
  function deleteEmployee(agentId) {
    return request("/v1/workbench/bots/" + enc(agentId), { method: "DELETE" });
  }
  function restoreEmployee(agentId) {
    return request("/v1/workbench/bots/" + enc(agentId) + "/restore",
      { method: "POST", body: {} }).then(function (data) {
        var e = mapBot(data && data.bot);
        if (!e) throw err("bad_response", "后端恢复响应缺少员工记录");
        return e;
      });
  }

  /* W3 用量真数据：GET /v1/usage/summary?days=30（账本汇总，费用未知
     价记 null + unknown_models，绝不按 0 充数）。无调用时 calls=0，
     页面诚实空态。 */
  function loadUsage(days) {
    return request("/v1/usage/summary?days=" + (Number(days) || 30)).then(function (d) {
      d = d || {};
      return {
        days: d.days || null, scope: String(d.scope || ""),
        calls: Number(d.calls || 0),
        tokensIn: Number(d.tokens_in || 0), tokensOut: Number(d.tokens_out || 0),
        totalTokens: Number(d.total_tokens || 0),
        cost: (d.cost === null || d.cost === undefined) ? null : Number(d.cost),
        costComplete: !!d.cost_complete,
        unknownModels: Array.isArray(d.unknown_models) ? d.unknown_models.map(String) : [],
        costMessage: String(d.cost_message || ""), budgetNote: String(d.budget_note || ""),
        byModel: (Array.isArray(d.by_model) ? d.by_model : []).map(function (m) {
          return { model: String(m.model || ""), calls: Number(m.calls || 0),
                   tokensIn: Number(m.tokens_in || 0), tokensOut: Number(m.tokens_out || 0),
                   cost: (m.cost === null || m.cost === undefined) ? null : Number(m.cost) };
        }),
        byBot: (Array.isArray(d.by_bot) ? d.by_bot : []).map(function (b) {
          return { botId: String(b.bot_id || ""), calls: Number(b.calls || 0),
                   totalTokens: Number(b.total_tokens || 0),
                   cost: (b.cost === null || b.cost === undefined) ? null : Number(b.cost),
                   models: Array.isArray(b.models) ? b.models.map(String) : [] };
        })
      };
    });
  }

  /* ③ 创建员工：POST /v1/workbench/bots 真落库，返回后端行映射。
     avatar_id/parent_agent_id/department/fallback_model_id/memory_scope/
     provider_id 为 Registry 增量字段：后端列落地前会被忽略（不报错），
     落地后同请求直接持久化。memory_scope 枚举 private/department/global；
     provider_id 为独立不可变 ID，可空（空 → null，不指定供应商）。 */
  function createEmployee(form, opts) {
    opts = opts || {};
    var scope = ["private", "department", "space", "company", "global"].indexOf(form.memoryScope) >= 0 ? form.memoryScope : "private";
    var providerId = String(form.providerId || "").trim();
    var body = {
      name: String(form.name || ""),
      sentence: String(form.desc || ""),
      job: String(form.role || ""),
      model_id: extractModelId(form.model),
      avatar_id: form.avatar_id || null,
      parent_agent_id: (form.parentAgentId && form.parentAgentId !== "jarvis") ? String(form.parentAgentId) : null,
      department: String(form.dept || ""),
      fallback_model_id: extractModelId(form.backupModel),
      memory_scope: scope,
      provider_id: providerId || null,
      company_id: form.companyId || null,
      space_id: form.spaceId || null,
      advanced_config: form.advancedConfig || null
    };
    return request("/v1/workbench/bots",
      { method: "POST", body: body, signal: opts.signal, timeoutMs: opts.timeoutMs,
        submissionId: opts.submissionId, idempotencyKey: opts.idempotencyKey }).then(function (data) {
      var e = mapBot(data && data.bot);
      if (!e) throw err("bad_response", "后端创建响应缺少员工记录");
      e.demotedLeads = (data && data.demoted_leads) || [];
      return e;
    });
  }

  /* five-audit：创建草稿（OpenMausBot creation_draft 真接线）。
     草稿不落库、不占名册；confirm 才经真实创建路径建 Bot，
     DELETE 丢弃零残留。advanced 只带后端白名单引用键（部门/上级/
     模型引用/权限与审批档位），六组 advanced_config 不进草稿——
     调用方确认后须 PATCH 补写，配置不丢。pk: 模型引用不进草稿
     （confirm 的 model_id 是上游模型名），绑定走创建后绑定步。 */
  function mapCreationDraft(d) {
    if (!d || !d.draft_id) return null;
    return { draftId: String(d.draft_id), status: String(d.status || ""),
             sentence: String(d.sentence || ""), name: String(d.name || ""),
             avatarId: d.avatar_id ? String(d.avatar_id) : null,
             advanced: (d.advanced && typeof d.advanced === "object") ? d.advanced : {},
             companyId: String(d.company_id || ""), spaceId: String(d.space_id || ""),
             employeeId: d.employee_id ? String(d.employee_id) : null,
             expiresAt: d.expires_at || null };
  }
  function createBotDraft(form) {
    var avatar = form.avatar_id ? String(form.avatar_id) : null;
    if (avatar === "jarvis-family-00") {
      return Promise.reject(err("validation_error",
        "JARVIS 本体头像不可走创建草稿，请直接确认创建"));
    }
    var sec = (form.advancedConfig && form.advancedConfig.security) || {};
    var advanced = {};
    if (form.dept) advanced.department = String(form.dept);
    if (form.parentAgentId && form.parentAgentId !== "jarvis") {
      advanced.parent_agent_id = String(form.parentAgentId);
    }
    var modelId = extractModelId(form.model);
    if (modelId && modelId.indexOf("pk:") !== 0) {
      advanced.provider_model_id = modelId;
    }
    var backupId = extractModelId(form.backupModel);
    if (backupId && backupId.indexOf("pk:") !== 0) {
      advanced.backup_model_id = backupId;
    }
    if (sec.permission_profile) {
      advanced.permission_profile_id = String(sec.permission_profile);
    }
    if (sec.approval_policy) {
      advanced.approval_policy_id = String(sec.approval_policy);
    }
    var body = { sentence: String(form.desc || ""), name: String(form.name || ""),
                 avatar_id: avatar, advanced: advanced,
                 company_id: form.companyId || null,
                 space_id: form.spaceId || null };
    return request("/v1/workbench/bots/creation-drafts",
      { method: "POST", body: body }).then(function (data) {
      var draft = mapCreationDraft(data && data.draft);
      if (!draft) throw err("bad_response", "后端草稿响应缺少草稿记录");
      return draft;
    });
  }
  function confirmBotDraft(draftId) {
    var id = String(draftId || "").trim();
    if (!id) return Promise.reject(err("validation_error", "缺少草稿 ID，不能确认"));
    return request("/v1/workbench/bots/creation-drafts/" + enc(id) + "/confirm",
      { method: "POST", body: {} }).then(function (data) {
      var e = mapBot(data && data.bot);
      if (!e) throw err("bad_response", "后端确认草稿响应缺少员工记录");
      e.demotedLeads = (data && data.demoted_leads) || [];
      e.creationDraft = mapCreationDraft(data && data.draft);
      return e;
    });
  }
  function discardBotDraft(draftId) {
    var id = String(draftId || "").trim();
    if (!id) return Promise.reject(err("validation_error", "缺少草稿 ID，不能丢弃"));
    return request("/v1/workbench/bots/creation-drafts/" + enc(id),
      { method: "DELETE" }).then(function (d) {
      return { discarded: String((d && d.discarded) || id),
               ok: !d || d.ok !== false };
    });
  }

  /* five-audit：成员邮箱 / 允许域名建议性校验（Rakazo 真接线）。
     fail-open：后端端口关/故障时 checked=false、matches=null，
     归一化原样保留三态，调用方必须明示「未校验」，绝不冒充通过；
     建议与不匹配都不阻断任何流程。 */
  function checkMemberEmail(companyId, email, allowedDomains) {
    var cid = String(companyId || "").trim();
    if (!cid) return Promise.reject(err("validation_error", "缺少空间 ID，不能校验邮箱"));
    return request("/v1/companies/" + enc(cid) + "/member-email/check",
      { method: "POST", body: { email: String(email || ""),
        allowed_domains: (allowedDomains || []).map(String) } })
      .then(function (d) {
        d = d || {};
        return { companyId: String(d.company_id || cid),
                 email: String(d.email || ""),
                 suggestion: d.suggestion ? String(d.suggestion) : null,
                 typoChecked: d.email_typo_checked === true,
                 allowedDomains: (d.allowed_domains || []).map(String),
                 invalidDomains: (d.invalid_domains || []).map(String),
                 domainsChecked: d.organization_domains_checked === true,
                 matchesAllowedDomains:
                   (d.matches_allowed_domains === true ||
                    d.matches_allowed_domains === false)
                     ? d.matches_allowed_domains : null };
      });
  }
  function validateAllowedDomains(companyId, domains) {
    var cid = String(companyId || "").trim();
    if (!cid) return Promise.reject(err("validation_error", "缺少空间 ID，不能校验域名"));
    return request("/v1/companies/" + enc(cid) + "/allowed-domains/validate",
      { method: "POST", body: { domains: (domains || []).map(String) } })
      .then(function (d) {
        d = d || {};
        return { companyId: String(d.company_id || cid),
                 checked: d.checked === true,
                 allowedDomains: (d.allowed_domains || []).map(String),
                 invalidDomains: (d.invalid_domains || []).map(String),
                 maxAllowedDomains: Number(d.max_allowed_domains || 0),
                 exceedsMax: d.exceeds_max === true,
                 valid: d.valid === true };
      });
  }

  function sessionIdFor(botId) {
    var id = (botId === "jarvis") ? (jarvisBotId || "jarvis") : String(botId);
    return "workbench-" + id;
  }

  function fmtTime(epochSec) {
    if (!epochSec) return "";
    var d = new Date(epochSec * 1000);
    return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
  }

  /* ⑤ 历史：GET /v1/chat/history?session_id=workbench-{bot_id}&limit=200
     响应 {history:[{turn,role,content,created_at,status}],total,has_more}，
     条目已按时间升序（最新 200 条）。无历史时后端回空数组，不报错。 */
  function loadHistory(botId) {
    var sid = sessionIdFor(botId);
    var path = "/v1/chat/history?session_id=" + encodeURIComponent(sid) + "&limit=200";
    return request(path).then(function (data) {
      var items = (data && Array.isArray(data.history)) ? data.history : [];
      return {
        sessionId: sid,
        total: Number((data && data.total) || items.length),
        hasMore: !!(data && data.has_more),
        messages: items.map(function (m) {
          return {
            from: m.role === "user" ? "me" : String(botId),
            text: String(m.content || ""),
            time: fmtTime(Number(m.created_at || 0)),
            turn: m.turn,
            status: m.status || "completed"
          };
        })
      };
    });
  }

  /* ④a 附件上传：POST /v1/files/upload（multipart，只写自己账号空间，
     返回逻辑 path；随聊天 attachments 引用，服务端校验归属与存在性）。
     dirPath 可选：文件区上传到当前目录，含 Space 共享/私有区逻辑路径
     （spaces/<sid>/shared|accounts/<自己>），服务端验 membership/viewer
     只读，拒时如实上抛（403 只读成员/404 非成员），不假装成功。 */
  function uploadFile(file, dirPath) {
    /* 上传同属创建类：双击合并、失败留键重试、成功换新键；指纹按
       文件元数据+目录，不同文件互不合并。401 重试复用同键。 */
    var fingerprint = submissionFingerprint("POST", "/v1/files/upload",
      { name: file && file.name, size: file && file.size,
        lastModified: file && file.lastModified,
        type: file && file.type, dirPath: dirPath || "" }, false, null);
    return idempotentSubmit(fingerprint, null, function (idempotencyKey) {
    function attempt() {
      var fd = new FormData();
      fd.append("file", file, file.name);
      if (dirPath) fd.append("path", String(dirPath));
      return rawFetch("/v1/files/upload", { method: "POST", body: fd, formData: true,
        idempotencyKey: idempotencyKey }, 60000)
        .then(function (resp) {
          return readText(resp).then(function (text) {
            if (!resp.ok) throw parseError(resp.status, text);
            var data;
            try { data = JSON.parse(text); } catch (e) { throw err("bad_response", "附件上传响应不是合法 JSON"); }
            if (!data || !data.path) throw err("bad_response", "附件上传响应缺少 path");
            return { path: data.path, name: file.name, size: data.size };
          });
        });
    }
    if (!token) return connect().then(attempt);
    return attempt().catch(function (e) {
      if (e && e.status === 401) { token = null; return connect().then(attempt); }
      throw e;
    });
    });
  }

  /* audit-frontend: SSE 帧分隔兼容 CRLF/LF/CR 混排（含 \r\n 跨 chunk
     切分时尾随 \r 先扣住）；未完成帧缓冲上限 4MiB，超限诚实报错。 */
  var SSE_BUF_MAX = 4 * 1024 * 1024;
  function drainSSE(buf, handleFrame, final) {
    var hold = (!final && buf.slice(-1) === "\r") ? "\r" : "";
    var work = hold ? buf.slice(0, -1) : buf;
    work = work.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
    var idx;
    while ((idx = work.indexOf("\n\n")) >= 0) {
      handleFrame(work.slice(0, idx));
      work = work.slice(idx + 2);
    }
    return work + hold;
  }
  function checkSSEBuf(buf, reader) {
    if (buf.length > SSE_BUF_MAX) {
      if (reader && reader.cancel) { try { reader.cancel(); } catch (e) {} }
      throw err("stream_too_large", "数据流单帧过大（超过 4MiB 未结束），已中断");
    }
  }

  /* ④ 聊天流式：POST /v1/chat/stream（SSE，data: {json} 逐帧）
     帧型 token{content} / tool{name,args,output} / error{code,message} /
     done{status,turn,session_id,correlation_id,error?,reason?,truncated?}。
     建流前拒绝（预算/权限/校验）以 HTTP 错误 JSON 返回，诚实上抛。
     client_request_id = 页面 requestId，后端据此幂等去重。 */
  function chatStream(opts) {
    var sid = sessionIdFor(opts.botId);
    var body = {
      message: String(opts.message || ""),
      session_id: sid,
      client_request_id: opts.clientRequestId || undefined,
      attachments: (opts.attachments && opts.attachments.length) ? opts.attachments : undefined
    };
    function attempt() {
      return rawFetch("/v1/chat/stream", { method: "POST", body: body }, 0).then(function (resp) {
        if (!resp.ok) {
          return resp.text().then(function (text) { throw parseError(resp.status, text); });
        }
        if (!resp.body || !resp.body.getReader) {
          throw err("bad_response", "浏览器不支持流式读取，无法接收回复");
        }
        var reader = resp.body.getReader();
        var decoder = new TextDecoder("utf-8");
        var buf = "", done = null;
        function handleFrame(frame) {
          frame.split("\n").forEach(function (line) {
            line = line.trim();
            if (line.indexOf("data:") !== 0) return;
            var payload = line.slice(5).trim();
            if (!payload || payload === "[DONE]") return;
            var evt;
            try { evt = JSON.parse(payload); } catch (e) { return; }
            if (evt.type === "token" && typeof evt.content === "string") {
              if (opts.onToken) opts.onToken(evt.content);
            } else if (evt.type === "tool") {
              if (opts.onTool) opts.onTool(evt);
            } else if (evt.type === "error") {
              if (opts.onError) opts.onError(err(evt.code || "stream_error", evt.message || "生成出错"));
            } else if (evt.type === "done") {
              done = evt;
            }
          });
        }
        function pump() {
          return reader.read().then(function (r) {
            if (r.done) {
              buf = drainSSE(buf, handleFrame, true);
              if (buf.trim()) handleFrame(buf);
              if (!done) throw err("stream_truncated", "回复流中断，未收到完成帧（内容可能不完整）");
              return done;
            }
            buf += decoder.decode(r.value, { stream: true });
            buf = drainSSE(buf, handleFrame, false);
            checkSSEBuf(buf, reader);
            return pump();
          });
        }
        return pump();
      });
    }
    if (!token) return connect().then(attempt);
    return attempt().catch(function (e) {
      if (e && e.status === 401) { token = null; return connect().then(attempt); }
      throw e;
    });
  }

  /* ===== W2：D 线 Model Hub / 权限中心 / 审批卡真 API =====
     形状实查 src/gateway/model_hub_api.py + permission_center_api.py
     及 src/model_hub/service.py、src/permission_center/service.py。
     凭证 write-only：api_key 只进请求体，响应只有 credential.present，
     本层永不保存/回显 Key。错误信封 detail.error.{code,message}。 */
  function enc(v) { return encodeURIComponent(String(v)); }
  function agentPath(agentId) {
    /* JARVIS系统入口绑定/权限挂在预建 Bot 的不可变 ID 上 */
    return enc(agentId === "jarvis" ? (jarvisBotId || "jarvis") : agentId);
  }
  /* Secret Space 归属（secret-space-ui）：只透传 id 标签，永不含明文。
     space_id 省略=Owner 不限域旧路径；给定（含 ""=无 Space 上下文）
     跨 Space 不可见不可用；旧无归属后端标 global_legacy/isolated:false，
     前端明示未隔离、不冒充已隔离。 */
  function mapOwnership(o) {
    if (!o || typeof o !== "object") return { scope: "global_legacy",
      spaceId: "", companyId: "", agentId: "", isolated: false };
    var spaceId = o.space_id ? String(o.space_id) : "";
    return { scope: spaceId ? "space" : "global_legacy", spaceId: spaceId,
      companyId: o.company_id ? String(o.company_id) : "",
      agentId: o.agent_id ? String(o.agent_id) : "",
      isolated: !!spaceId && o.isolated !== false };
  }
  function spaceQs(spaceId) {
    return (spaceId === undefined || spaceId === null) ? ""
      : "?space_id=" + enc(spaceId);
  }
  function putOwnership(body, opts) {
    if (!opts) return body;
    if (opts.spaceId !== undefined) body.space_id = opts.spaceId;
    if (opts.companyId !== undefined) body.company_id = opts.companyId;
    if (opts.agentId !== undefined) body.agent_id = opts.agentId;
    return body;
  }

  /* 页面旧值 → 后端枚举（adapter_type / protocol 实查 service 常量） */
  var ADAPTER_TYPE_MAP = { gemini: "google_gemini", lmstudio: "lm_studio", custom: "custom_endpoint" };
  var PROTOCOL_MAP = {
    "openai-compatible": "openai_chat", openai: "openai_chat",
    anthropic: "anthropic_messages", gemini: "gemini_generate", ollama: "ollama"
  };
  function sourceLabelOf(authKind, displayName, isMock) {
    if (isMock) return "Mock·" + displayName;
    if (authKind === "subscription_oauth") return "订阅·" + displayName;
    if (authKind === "api_key") return "API Key·" + displayName;
    return "本地·" + displayName;
  }
  function mapProvider(p) {
    if (!p || !p.provider_id) return null;
    return {
      providerId: String(p.provider_id),
      displayName: String(p.display_name || ""),
      adapterType: String(p.adapter_type || ""),
      protocol: String(p.protocol || ""),
      baseUrl: p.base_url || "",
      authKind: String(p.auth_kind || ""),
      isMock: !!p.is_mock,
      status: String(p.status || "not_connected"),
      lastError: p.last_error ? { code: String(p.last_error.code || ""), message: String(p.last_error.message || "") } : null,
      credentialPresent: !!(p.credential && p.credential.present),
      credentialUpdatedAt: (p.credential && p.credential.updated_at) || null,
      sourceLabel: sourceLabelOf(p.auth_kind, p.display_name || "", !!p.is_mock),
      accounts: (Array.isArray(p.accounts) ? p.accounts : []).map(function (a) {
        return { accountId: String(a.account_id), label: String(a.label || ""),
                 credentialPresent: !!(a.credential && a.credential.present),
                 ownership: mapOwnership(a.ownership) };
      }),
      ownership: (function () {
        var accts = (Array.isArray(p.accounts) ? p.accounts : [])
          .map(function (a) { return mapOwnership(a.ownership); });
        if (!accts.length) return mapOwnership(null);
        var first = accts[0];
        var mixed = accts.some(function (o) {
          return o.scope !== first.scope || o.spaceId !== first.spaceId; });
        return mixed ? { scope: "mixed", spaceId: "", companyId: "",
          agentId: "", isolated: false } : first;
      })()
    };
  }
  function mapModel(m, providerById) {
    if (!m || !m.model_pk) return null;
    var prov = providerById && providerById[m.provider_id];
    var label = prov ? prov.sourceLabel : sourceLabelOf("", m.provider_id, false);
    return {
      modelPk: String(m.model_pk),
      modelRef: String(m.model_ref || ""),
      providerId: String(m.provider_id || ""),
      upstreamModelId: String(m.upstream_model_id || ""),
      displayName: String(m.display_name || m.upstream_model_id || ""),
      capabilities: m.capabilities || {},
      capabilitySource: String(m.capability_source || "unknown"),
      contextLength: m.context_length || null,
      enabled: m.enabled !== false,
      source: String(m.source || ""),
      sourceLabel: label,
      /* 页面显示串：来源 + 具体模型，分得清订阅 vs API */
      display: label + " · " + String(m.upstream_model_id || "")
    };
  }
  function mapBinding(b) {
    if (!b) return null;
    return {
      agentId: String(b.agent_id || ""), mode: String(b.mode || "inherit_global"),
      defaultModelPk: b.default_model_pk || null, defaultModelRef: b.default_model_ref || null,
      fallbackModelPk: b.fallback_model_pk || null, fallbackModelRef: b.fallback_model_ref || null,
      fallbackPolicy: String(b.fallback_policy || "on_error"),
      taskRules: Array.isArray(b.task_rules) ? b.task_rules : []
    };
  }
  function mapResolve(r) {
    if (!r) return null;
    /* realfix2-C: 无模型是正常空状态，后端 200 {resolved:false}，
       不假装有模型，也不产生 console 400。 */
    if (r.resolved === false) return { unresolved: true,
      code: String(r.code || "no_model_configured"),
      message: String(r.message || "未设置模型"), modelPk: null, display: "" };
    return {
      modelPk: r.model_pk || null, upstreamModelId: String(r.upstream_model_id || ""),
      displayName: String(r.display_name || ""), providerId: String(r.provider_id || ""),
      providerDisplayName: String(r.provider_display_name || ""),
      authKind: String(r.auth_kind || ""), isMock: !!r.is_mock,
      providerStatus: String(r.provider_status || ""),
      credentialPresent: !!r.credential_present,
      credentialOwnership: mapOwnership(r.credential_ownership),
      sourceLabel: String(r.source_label || ""),
      display: String(r.source_label || "") + " · " + String(r.upstream_model_id || ""),
      selection: String(r.selection || ""), fallbackPolicy: String(r.fallback_policy || ""),
      fallback: r.fallback ? {
        modelPk: r.fallback.model_pk || null,
        display: String(r.fallback.source_label || "") + " · " + String(r.fallback.upstream_model_id || "")
      } : null,
      fallbackError: r.fallback_error ? { code: String(r.fallback_error.code || ""), message: String(r.fallback_error.message || "") } : null
    };
  }

  function listSubscriptionPresets() {
    return request("/api/v2/model-hub/subscription-presets").then(function (d) {
      return {
        customOAuthSupported: !!(d && d.custom_oauth_supported),
        presets: ((d && d.presets) || []).map(function (p) {
          return { id: String(p.id), displayName: String(p.display_name || p.id),
                   status: String(p.status || ""), supported: !!p.supported,
                   fallback: p.fallback || null, message: String(p.message || ""),
                   note: String(p.note || "") };
        })
      };
    });
  }
  /* OAuth 发起：{preset_id|custom, client_id, redirect_uri} → {authorization_url,state} */
  function startOAuth(opts) {
    var body = { redirect_uri: String(opts.redirectUri || "") };
    if (opts.presetId) body.preset_id = String(opts.presetId);
    if (opts.custom) body.custom = opts.custom;
    if (opts.clientId) body.client_id = String(opts.clientId);
    /* 发起时绑定建号配置，callback 以后端 pending 记录为准 */
    if (opts.displayName) body.display_name = String(opts.displayName);
    if (opts.baseUrl) body.base_url = String(opts.baseUrl);
    if (opts.protocol) body.protocol = String(opts.protocol);
    putOwnership(body, opts); /* 发起时绑 Space，callback 不得改绑 */
    return request("/api/v2/model-hub/oauth/start", { method: "POST", body: body })
      .then(function (d) { return { authorizationUrl: String(d.authorization_url || ""), state: String(d.state || "") }; });
  }
  /* OAuth 回调兑换：{code,state,preset_id|custom,client_id,redirect_uri} → {provider,token}；
     token 形状不回显凭证原文（后端只回状态），页面只用 provider。 */
  function completeOAuth(opts) {
    opts = opts || {};
    /* audit-frontend: pending 缺失拒绝兑换在页面层（liveOAuthReturn 查
       sessionStorage 发起记录）；本层再守 state 缺失不兑换。preset/custom
       可省略（配置绑在后端 pending，契约如此），不在此误拒。 */
    if (!opts.state) {
      return Promise.reject(err("oauth_pending_missing",
        "授权回调缺少本机发起记录（pending），已拒绝兑换，订阅未连接。请重新发起订阅连接。"));
    }
    var body = { code: String(opts.code || ""), state: String(opts.state || ""),
                 redirect_uri: String(opts.redirectUri || "") };
    if (opts.presetId) body.preset_id = String(opts.presetId);
    if (opts.custom) body.custom = opts.custom;
    if (opts.clientId) body.client_id = String(opts.clientId);
    if (opts.displayName) body.display_name = String(opts.displayName);
    if (opts.baseUrl) body.base_url = String(opts.baseUrl);
    if (opts.protocol) body.protocol = String(opts.protocol);
    putOwnership(body, opts); /* 与发起一致才放行，改绑后端拒绝 */
    /* 官方页拒绝/出错：透传 error 让后端消费 pending（state 不可复用）。 */
    if (opts.error) body.error = String(opts.error);
    if (opts.errorDescription) body.error_description = String(opts.errorDescription).slice(0, 300);
    return request("/api/v2/model-hub/oauth/callback", { method: "POST", body: body, timeoutMs: 60000 })
      .then(function (d) { return { provider: mapProvider(d && d.provider) }; });
  }
  /* OIDC discovery：issuer → 校验后的授权/token 端点（后端校验） */
  function oidcDiscover(issuerUrl) {
    return request("/api/v2/model-hub/oauth/oidc-discover",
      { method: "POST", body: { issuer_url: String(issuerUrl || "") }, timeoutMs: 30000 })
      .then(function (d) {
        return { issuer: String(d.issuer || ""),
                 authorizationUrl: String(d.authorization_url || ""),
                 tokenUrl: String(d.token_url || ""),
                 scopesSupported: Array.isArray(d.scopes_supported) ? d.scopes_supported : [],
                 pkceS256: d.pkce_s256 === undefined ? null : d.pkce_s256 };
      });
  }
  /* 显式刷新订阅 token；失败由后端诚实报错，不假装已连接 */
  function refreshOAuth(providerId, spaceId) {
    return request("/api/v2/model-hub/providers/" + enc(providerId) + "/oauth/refresh" + spaceQs(spaceId),
      { method: "POST", body: {}, timeoutMs: 60000 })
      .then(function (d) { return { ok: !!d.ok, provider: mapProvider(d && d.provider) }; });
  }

  function listProviders(spaceId) {
    return request("/api/v2/model-hub/providers" + spaceQs(spaceId)).then(function (d) {
      return ((d && d.providers) || []).map(mapProvider).filter(Boolean);
    });
  }
  /* 添加供应商：apiKey write-only，进请求体后本层不留副本。 */
  function createProvider(form) {
    var type = String(form.adapterType || "openai_compatible");
    var body = {
      display_name: String(form.displayName || ""),
      adapter_type: ADAPTER_TYPE_MAP[type] || type,
      protocol: PROTOCOL_MAP[String(form.protocol || "")] || String(form.protocol || "openai_chat"),
      base_url: String(form.baseUrl || "").trim() || null,
      auth_kind: form.authKind || "api_key"
    };
    if (form.apiKey) body.api_key = String(form.apiKey);
    if (form.accountLabel) body.account_label = String(form.accountLabel);
    putOwnership(body, form);
    return request("/api/v2/model-hub/providers", { method: "POST", body: body })
      .then(mapProvider);
  }
  function updateProviderKey(providerId, apiKey) {
    /* 只换 Key 不动归属（后端 preserve），不借换 Key 改绑。 */
    return request("/api/v2/model-hub/providers/" + enc(providerId),
      { method: "PATCH", body: { api_key: String(apiKey || "") } }).then(mapProvider);
  }
  function setProviderOwnership(providerId, ownership) {
    /* 改绑/解绑（spaceId ""=解绑回 global_legacy），不触碰 Key 值。 */
    var body = putOwnership({}, ownership || {});
    return request("/api/v2/model-hub/providers/" + enc(providerId),
      { method: "PATCH", body: body }).then(mapProvider);
  }
  function setProviderStatus(providerId, status) {
    return request("/api/v2/model-hub/providers/" + enc(providerId),
      { method: "PATCH", body: { status: String(status) } }).then(mapProvider);
  }
  function deleteProvider(providerId) {
    return request("/api/v2/model-hub/providers/" + enc(providerId), { method: "DELETE" });
  }
  function testConnection(providerId, spaceId) {
    return request("/api/v2/model-hub/providers/" + enc(providerId) + "/test-connection" + spaceQs(spaceId),
      { method: "POST", body: {}, timeoutMs: 60000 }).then(function (d) {
      return { ok: !!d.ok, isMock: !!d.is_mock,
               discoverySupported: d.discovery_supported !== false,
               modelCount: Number(d.model_count || 0),
               error: d.error ? { code: String(d.error.code || ""), message: String(d.error.message || "") } : null,
               note: String(d.note || "") };
    });
  }
  /* 发现模型：后端真拉上游并持久化；响应 {discovery_supported,models,error,persisted} */
  function discoverModels(providerId, spaceId) {
    return request("/api/v2/model-hub/providers/" + enc(providerId) + "/discover-models" + spaceQs(spaceId),
      { method: "POST", body: {}, timeoutMs: 60000 }).then(function (d) {
      return {
        discoverySupported: !!(d && d.discovery_supported),
        error: (d && d.error) ? { code: String(d.error.code || ""), message: String(d.error.message || "") } : null,
        discovered: ((d && d.models) || []).map(function (m) {
          return { upstreamModelId: String(m.upstream_model_id || ""),
                   displayName: String(m.display_name || m.upstream_model_id || ""),
                   capabilities: m.capabilities || {},
                   capabilitySource: String(m.capability_source || "unknown"),
                   contextLength: m.context_length || null };
        }),
        persisted: ((d && d.persisted) || []).map(function (m) { return mapModel(m, null); }).filter(Boolean)
      };
    });
  }
  /* 保存前预览发现：Key 只进本次请求体，后端不落库不回显；
     列表回 UI 选默认+备用后再保存绑定。 */
  function discoverPreview(form) {
    var type = String(form.adapterType || "openai_compatible");
    var body = {
      adapter_type: ADAPTER_TYPE_MAP[type] || type,
      protocol: PROTOCOL_MAP[String(form.protocol || "")] || String(form.protocol || "") || null,
      base_url: String(form.baseUrl || "").trim() || null
    };
    if (form.apiKey) body.api_key = String(form.apiKey);
    return request("/api/v2/model-hub/discover-preview",
      { method: "POST", body: body, timeoutMs: 60000 }).then(function (d) {
      return {
        discoverySupported: !!(d && d.discovery_supported),
        protocol: String((d && d.protocol) || ""),
        baseUrl: (d && d.base_url) || "",
        error: (d && d.error) ? { code: String(d.error.code || ""), message: String(d.error.message || "") } : null,
        discovered: ((d && d.models) || []).map(function (m) {
          return { upstreamModelId: String(m.upstream_model_id || ""),
                   displayName: String(m.display_name || m.upstream_model_id || ""),
                   capabilities: m.capabilities || {},
                   capabilitySource: String(m.capability_source || "unknown"),
                   contextLength: m.context_length || null };
        })
      };
    });
  }
  function listModels(providers) {
    var byId = {};
    (providers || []).forEach(function (p) { byId[p.providerId] = p; });
    return request("/api/v2/model-hub/models").then(function (d) {
      return ((d && d.models) || []).map(function (m) { return mapModel(m, byId); }).filter(Boolean);
    });
  }
  function createModel(providerId, upstreamModelId, displayName) {
    return request("/api/v2/model-hub/providers/" + enc(providerId) + "/models",
      { method: "POST", body: { upstream_model_id: String(upstreamModelId || ""),
          display_name: displayName || null, source: "manual" } })
      .then(function (m) { return mapModel(m, null); });
  }
  function getGlobalDefault(providers) {
    var byId = {};
    (providers || []).forEach(function (p) { byId[p.providerId] = p; });
    return request("/api/v2/model-hub/global-default").then(function (d) {
      return mapGlobalDefault(d, byId);
    });
  }
  function mapGlobalDefault(d, byId) {
    return { modelPk: (d && d.model_pk) || null,
             model: d && d.model ? mapModel(d.model, byId) : null,
             invalid: !!(d && d.invalid),
             fallbackModelPk: (d && d.fallback_model_pk) || null,
             fallbackModel: d && d.fallback_model ? mapModel(d.fallback_model, byId) : null,
             fallbackInvalid: !!(d && d.fallback_invalid) };
  }
  /* fallbackModelPk: undefined=保持原备用，null=清除，pk=设置 */
  function setGlobalDefault(modelPk, providers, fallbackModelPk) {
    var body = { model_pk: modelPk || null };
    if (fallbackModelPk !== undefined) body.fallback_model_pk = fallbackModelPk || null;
    return request("/api/v2/model-hub/global-default",
      { method: "PUT", body: body }).then(function (d) {
      var byId = {};
      (providers || []).forEach(function (p) { byId[p.providerId] = p; });
      return mapGlobalDefault(d, byId);
    });
  }
  /* 模型面板一次加载：预设 + 供应商 + 模型 + 全局默认（来源标注齐全） */
  function loadModelHub(spaceId) {
    return Promise.all([listSubscriptionPresets(), listProviders(spaceId)]).then(function (r) {
      var presets = r[0], providers = r[1];
      return Promise.all([listModels(providers), getGlobalDefault(providers)])
        .then(function (r2) {
          return { presets: presets.presets, customOAuthSupported: presets.customOAuthSupported,
                   providers: providers, models: r2[0], globalDefault: r2[1] };
        });
    });
  }
  function getModelBinding(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/model-binding")
      .then(function (d) { return mapBinding(d && d.binding); });
  }
  /* 员工绑定具体模型+备用：mode independent 须 default_model_pk；
     inherit_global 可带备用。task_rules 本步不改（传空保持后端语义）。 */
  function setModelBinding(agentId, opts) {
    var body = {
      mode: opts.defaultModelPk ? "independent" : "inherit_global",
      default_model_pk: opts.defaultModelPk || null,
      fallback_model_pk: opts.fallbackModelPk || null,
      fallback_policy: opts.fallbackModelPk ? (opts.fallbackPolicy || "on_error") : "never",
      task_rules: opts.taskRules || []
    };
    return request("/api/v2/agents/" + agentPath(agentId) + "/model-binding",
      { method: "PUT", body: body, signal: opts.signal, timeoutMs: opts.timeoutMs }).then(mapBinding);
  }
  function resolveModel(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/model-resolve").then(mapResolve);
  }

  /* ---- 权限中心 ---- */
  var PERM_MODE_LABEL = { inherit_global: "继承全局默认", all_open: "全部开放（可用能力）",
    readonly: "只读", custom: "自定义（逐项）", template: "模板" };
  var APPROVAL_MODE_LABEL = { ask_all: "全部动作先经你批准", ask_risky: "重要动作先经你批准",
    auto_all: "全部开放（不逐项审批；付款 / 购买 / 合同 / 支出 / API Key 仍需 Hughes 确认）" };
  function mapPermission(d) {
    if (!d) return null;
    var cats = d.categories || {}, grants = d.grants || {};
    return {
      agentId: String(d.agent_id || ""), mode: String(d.mode || "inherit_global"),
      modeLabel: PERM_MODE_LABEL[d.mode] || String(d.mode || ""),
      profileId: d.profile_id || null,
      counts: d.counts || { granted: 0, available: 0, total: 0 },
      paused: !!d.paused, expired: !!d.expired, expiresAt: d.expires_at || null,
      scopeSummary: String(d.scope_summary || ""),
      grants: grants,
      categories: Object.keys(cats).map(function (key) {
        return { key: key, label: String(cats[key].label || key),
                 available: cats[key].available !== false,
                 actions: (cats[key].actions || []).map(function (act) {
                   return { action: act, state: (grants[key] && grants[key][act]) || "denied" };
                 }) };
      })
    };
  }
  function mapApprovalPolicy(d) {
    if (!d) return null;
    return {
      agentId: String(d.agent_id || ""), bindingMode: String(d.binding_mode || "inherit_global"),
      mode: String(d.mode || "ask_risky"),
      modeLabel: APPROVAL_MODE_LABEL[d.mode] || String(d.mode || ""),
      rules: d.rules || {}, source: String(d.source || ""),
      reservedOperations: d.reserved_operations || [],
      reservedNote: String(d.reserved_note || "")
    };
  }
  function getPermission(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/permission-profile").then(mapPermission);
  }
  /* 分类开关：mode custom + 全量 grants（缺项后端补 denied，故传全量） */
  function setPermission(agentId, mode, grants, opts) {
    opts = opts || {};
    var body = { mode: String(mode) };
    if (grants) body.grants = grants;
    return request("/api/v2/agents/" + agentPath(agentId) + "/permission-profile",
      { method: "PUT", body: body, signal: opts.signal, timeoutMs: opts.timeoutMs }).then(mapPermission);
  }
  /* grant-all 两段式：confirm=false 只回范围预览不生效；确认后才全开可用能力 */
  function grantAll(agentId, confirm, opts) {
    opts = opts || {};
    return request("/api/v2/agents/" + agentPath(agentId) + "/permission-profile/grant-all",
      { method: "POST", body: { confirm: !!confirm }, signal: opts.signal, timeoutMs: opts.timeoutMs }).then(function (d) {
      if (!confirm) return { preview: true, scopeSummary: String(d.scope_summary || ""),
        counts: d.counts || {}, unconnectedCategories: d.unconnected_categories || [],
        reservedOperations: d.reserved_operations || [] };
      var mapped = mapPermission(d);
      mapped.grantAll = d.grant_all || null;
      return mapped;
    });
  }
  function revokeAll(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/permission-profile/revoke-all",
      { method: "POST", body: {} }).then(mapPermission);
  }
  function pauseAgent(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/pause",
      { method: "POST", body: {} }).then(mapPermission);
  }
  function resumeAgent(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/resume",
      { method: "POST", body: {} }).then(mapPermission);
  }
  function getApprovalPolicy(agentId) {
    return request("/api/v2/agents/" + agentPath(agentId) + "/approval-policy").then(mapApprovalPolicy);
  }
  function setApprovalPolicy(agentId, mode, opts) {
    opts = opts || {};
    return request("/api/v2/agents/" + agentPath(agentId) + "/approval-policy",
      { method: "PUT", body: { mode: String(mode) }, signal: opts.signal, timeoutMs: opts.timeoutMs }).then(mapApprovalPolicy);
  }
  /* 员工详情一次加载：权限 + 审批 + 绑定 + 解析（解析失败诚实带回，不拖垮其余） */
  function loadAgentAccess(agentId) {
    return Promise.all([
      getPermission(agentId), getApprovalPolicy(agentId), getModelBinding(agentId),
      resolveModel(agentId).then(function (r) { return { resolve: r, resolveError: null }; },
        function (e) { return { resolve: null, resolveError: errorText(e) }; })
    ]).then(function (r) {
      return { permission: r[0], approval: r[1], binding: r[2],
               resolve: r[3].resolve, resolveError: r[3].resolveError };
    });
  }

  /* ---- 审批卡 ---- */
  function mapApprovalRequest(r) {
    if (!r || !r.request_id) return null;
    var card = r.card || {};
    return {
      requestId: String(r.request_id), agentId: String(r.agent_id || ""),
      sessionId: r.session_id || null, category: r.category || null,
      action: r.action || null, operationType: String(r.operation_type || "general"),
      title: String(r.title || ""), detail: String(r.detail || ""),
      reserved: !!(r.reserved || card.reserved_boundary),
      status: String(r.status || "pending"),
      createdAt: String(r.created_at || ""), expiresAt: r.expires_at || null,
      decidedBy: r.decided_by || null, decidedAt: r.decided_at || null,
      note: String(r.decision_note || r.note || "")
    };
  }
  function listApprovalRequests(opts) {
    opts = opts || {};
    var qs2 = [];
    if (opts.agentId) qs2.push("agent_id=" + enc(opts.agentId === "jarvis" ? (jarvisBotId || "jarvis") : opts.agentId));
    if (opts.status) qs2.push("status=" + enc(opts.status));
    if (opts.sessionId) qs2.push("session_id=" + enc(opts.sessionId));
    return request("/api/v2/approval-requests" + (qs2.length ? "?" + qs2.join("&") : ""))
      .then(function (d) {
        return (Array.isArray(d) ? d : []).map(mapApprovalRequest).filter(Boolean);
      });
  }
  function decideApprovalRequest(requestId, approve, note) {
    return request("/api/v2/approval-requests/" + enc(requestId) + (approve ? "/approve" : "/reject"),
      { method: "POST", body: { note: String(note || "") } }).then(mapApprovalRequest);
  }

  /* ---- 技能草稿（f-draft-chain 后端：校验→待审队列→审批卡→注册） ----
     草稿队列与决定走技能端点（有待批卡时后端同走决定漏斗）；
     审批中心卡走 workflow 审批中心 allow-once/deny（决定漏斗），
     卡本身不带校验/风险，按 ref_id 与草稿队列合并补齐。 */
  function mapSkillDraft(r) {
    if (!r || !r.id) return null;
    var m = r.metadata || {};
    var findings = Array.isArray(m.risk_findings) ? m.risk_findings.map(String) : [];
    return {
      id: String(r.id), name: String(r.name || "未命名草稿"),
      description: String(r.description || ""), enabled: !!r.enabled,
      status: String(m.status || ""), grade: String(m.grade || ""),
      slug: String(m.slug || ""),
      validationStatus: String(m.validation_status || ""),
      riskFindings: findings,
      blocked: String(m.grade || "") === "D" || findings.length > 0 ||
        String(m.validation_status || "") === "blocked",
      approvalId: String(m.approval_id || ""),
      approvalStatus: String(m.approval_status || ""),
      defaultAvailable: !!m.default_available,
      submittedBy: String(m.submitted_by || ""), taskId: String(m.task_id || ""),
      /* 复盘来源（draft-review 漏斗 metadata；旧草稿无此字段为空） */
      reviewSourceKind: String(m.review_source_kind || ""),
      reviewSourceId: String(m.review_source_id || ""),
      reviewOutcome: String(m.review_outcome || ""),
      reviewEmployeeId: String(m.review_employee_id || ""),
      reviewOccurredAt: String(m.review_occurred_at || ""),
      reviewDefinitionId: String(m.review_definition_id || ""),
      reviewCompletedCount: (m.review_completed_step_count != null
        ? m.review_completed_step_count : m.review_completed_task_count),
      reviewFailedCount: (m.review_failed_step_count != null
        ? m.review_failed_step_count : m.review_failed_task_count),
      /* 跨源合并的第二来源（同证据只一份草稿，来源并入不丢） */
      reviewMergedSources: Array.isArray(m.review_merged_sources)
        ? m.review_merged_sources.filter(function (s) {
            return s && (s.kind || s.source_id);
          }).map(function (s) {
            return String(s.kind || "") + ":" + String(s.source_id || "");
          })
        : [],
      contentPreview: String(r.content_preview || ""),
      contentTruncated: !!r.content_truncated,
      createdAt: String(r.created_at || "")
    };
  }
  function listSkillDrafts() {
    return request("/v1/skills/learn/drafts").then(function (d) {
      return ((d && d.drafts) || []).map(mapSkillDraft).filter(Boolean);
    });
  }
  function decideSkillDraft(skillId, approve) {
    return request("/v1/skills/learn/" + enc(needId(skillId, "草稿 ID")) +
      (approve ? "/approve" : "/reject"), { method: "POST", body: {} })
      .then(mapSkillDraft);
  }
  function listSkillDraftApprovals() {
    var cards = request("/v1/approvals-center?status=pending&kind=skill_draft")
      .then(function (d) {
        var out = [];
        ((d && d.groups) || []).forEach(function (g) {
          (g.approvals || []).forEach(function (a) { out.push(a); });
        });
        return out;
      });
    /* 草稿队列读不到时卡仍要显示（校验/风险标未知，不冒充已校验） */
    var drafts = listSkillDrafts().then(
      function (rows) { return { rows: rows, error: "" }; },
      function (e) { return { rows: [], error: errorText(e) }; });
    return Promise.all([cards, drafts]).then(function (pair) {
      var byId = {};
      pair[1].rows.forEach(function (r) { byId[r.id] = r; });
      return pair[0].map(function (a) {
        var draft = byId[String(a.ref_id || "")] || null;
        return {
          approvalId: String(a.approval_id || ""), kind: "skill_draft",
          refId: String(a.ref_id || ""), title: String(a.title || ""),
          reason: String(a.reason || ""), impact: String(a.impact || ""),
          status: String(a.status || "pending"),
          canDecide: a.can_decide !== false,
          createdAt: a.created_at || null, expiresAt: a.expires_at || null,
          draft: draft, draftError: draft ? "" : pair[1].error
        };
      }).filter(function (c) { return c.approvalId; });
    });
  }
  function decideSkillDraftApproval(approvalId, approve) {
    return request("/v1/approvals-center/" + enc(needId(approvalId, "审批 ID")) +
      (approve ? "/allow-once" : "/deny"),
      { method: "POST", body: { comment: "审批中心决定" } });
  }


  /* ===== realfix-D：公司 / Space 真 API（一公司一 Space，后端自动建） ===== */
  function mapCompany(c) {
    if (!c || !c.company_id) return null;
    return { companyId: String(c.company_id), spaceId: c.space_id ? String(c.space_id) : "",
             name: String(c.name || ""), owner: String(c.owner || ""),
             createdAt: c.created_at || null };
  }
  function listCompanies() {
    return request("/v1/companies").then(function (d) {
      return ((d && d.companies) || []).map(mapCompany).filter(Boolean);
    });
  }
  function createCompany(name, opts) {
    opts = opts || {};
    return request("/v1/companies", { method: "POST", body: { name: String(name || "") },
      signal: opts.signal, timeoutMs: opts.timeoutMs,
      submissionId: opts.submissionId, idempotencyKey: opts.idempotencyKey }).then(function (d) {
      var c = mapCompany(d && d.company);
      if (!c) throw err("bad_response", "后端建公司响应缺少公司记录");
      return c;
    });
  }
  function renameCompany(companyId, name) {
    return request("/v1/companies/" + enc(companyId),
      { method: "PATCH", body: { name: String(name || "") } })
      .then(function (d) { return mapCompany(d && d.company); });
  }
  function deleteCompany(companyId) {
    return request("/v1/companies/" + enc(companyId), { method: "DELETE" });
  }
  /* 任务按 Space 真过滤（后端台账 assignee 归属推导，见 JOURNAL-realfix-B） */
  function listTasks(spaceId) {
    var path = "/v1/tasks?limit=100" + (spaceId ? "&space_id=" + enc(spaceId) : "");
    return request(path).then(function (d) {
      var items = (d && (d.tasks || d.items)) || [];
      return { spaceId: (d && d.space_id) || spaceId || "",
        tasks: items.map(function (t) {
          return { id: String(t.id || t.task_id || ""), title: String(t.title || t.name || ""),
                   status: String(t.status || ""), assigneeId: String(t.assignee_id || ""),
                   assigneeName: String(t.assignee_name || "") };
        }) };
    });
  }
  /* 聊天会话按 Space 真过滤（只留该 Space 员工 workbench 会话） */
  function listChatSessions(spaceId) {
    var path = "/v1/chat/sessions" + (spaceId ? "?space_id=" + enc(spaceId) : "");
    return request(path).then(function (d) {
      var items = (d && (d.sessions || d.items)) || [];
      var titles = (d && d.titles && typeof d.titles === "object") ? d.titles : {};
      return items.map(function (x) {
        /* 后端实形:sessions 为裸 id 字符串数组 + titles 字典;
           兼容对象数组形,两形都不丢 id/标题。 */
        if (typeof x === "string") {
          return { sessionId: x, title: String(titles[x] || ""), updatedAt: null };
        }
        x = x || {};
        var sid = String(x.session_id || x.id || "");
        return { sessionId: sid,
                 title: String(x.title || titles[sid] || ""), updatedAt: x.updated_at || null };
      });
    });
  }

  /* ===== 跨设备同数据：版本探针 + 设备配对 =====
     双端轮询 /version 比 snapshot_version，变了才重拉各集合；
     配对码生成/设备列表/撤销只在本机桌面可用（后端回环门禁）；
     claim 输入配对码在手机（经 relay 转发）与桌面同一界面。 */
  /* 同步版本探针归一化：snapshotVersion 双端一致才算同数据；
     degraded 非空 = 有集合读不到（后端存储异常），版本相同也
     不代表完整，调用方必须明示、不得宣称已同步一致。 */
  function crossDeviceVersion() {
    return request("/v1/cross-device/version").then(function (d) {
      d = d || {};
      var collections = {};
      Object.keys(d.collections || {}).forEach(function (name) {
        var c = d.collections[name] || {};
        collections[name] = {
          count: Number(c.count || 0),
          version: String(c.version || ""),
          available: c.available !== false,
          total: (c.total === undefined || c.total === null)
            ? null : Number(c.total),
          truncated: c.truncated === true
        };
      });
      return {
        principal: String(d.principal || ""),
        generatedAt: Number(d.generated_at || 0),
        snapshotVersion: String(d.snapshot_version || ""),
        degraded: Array.isArray(d.degraded) ? d.degraded.map(String) : [],
        collections: collections
      };
    });
  }
  function crossDeviceSnapshot() {
    return request("/v1/cross-device/snapshot");
  }
  function createPairingCode() {
    return request("/v1/cross-device/pairing-codes", { method: "POST", body: {} });
  }
  function listPairedDevices() {
    return request("/v1/cross-device/devices").then(function (d) {
      return (d && d.devices) || [];
    });
  }
  /* 撤销已配对设备：Owner 专属 + 后端二次确认语义。调用方必须先
     双重确认（看清设备名、再次确认），这里才带 confirm=true；后端
     缺 confirm 回 confirm_required 且不撤销，非 Owner 回
     device_revoke_owner_only / 他人设备 404，错误码原样透传。
     成功回归一化结果（含 auditRecorded 是否已记审计、alreadyRevoked
     是否此前已撤销），不回任何令牌/secret。 */
  function revokePairedDevice(deviceId) {
    var id = String(deviceId || "").trim();
    if (!id) {
      return Promise.reject(err("validation_error", "缺少设备 ID，不能撤销"));
    }
    return request("/v1/cross-device/devices/" + enc(id) + "?confirm=true",
      { method: "DELETE" }).then(function (d) {
      d = d || {};
      return {
        device: d.device || null,
        alreadyRevoked: d.already_revoked === true,
        revokedTokenJtis: Number(d.revoked_token_jtis || 0),
        revokedRelayTokens: Number(d.revoked_relay_tokens || 0),
        relayCookieDropped: d.relay_cookie_dropped === true,
        auditRecorded: d.audit_recorded === true
      };
    });
  }
  /* 手机输入配对码 claim：POST 既有 claim 端点。body 只发 code 与
     device_name，绝不带 relay id——绑定哪个 relay 设备由网关按
     relay 转发的可信头判定，body 里的 relay id 网关永不采信。
     成功回绑定结果 boundToRelay 明示（true=已与手机中继统一为
     一条记录；false=未经中继、仅配对码身份）；device_secret 是
     设备凭证、页面不需要，不回页面少暴露一份。失败原样抛
     {code,message,status}（pairing_code_invalid / device_revoked /
     pairing_principal_mismatch），调用方明示错误码、不冒充成功。 */
  function claimPairingCode(code, deviceName) {
    var c = String(code || "").trim();
    if (c.length < 4 || c.length > 32) {
      return Promise.reject(err("validation_error", "配对码长度不对，请核对电脑上显示的配对码"));
    }
    var name = String(deviceName || "").trim().slice(0, 64);
    return request("/v1/cross-device/pair", {
      method: "POST",
      body: { code: c, device_name: name || "手机" }
    }).then(function (d) {
      d = d || {};
      return {
        deviceId: String(d.device_id || ""),
        name: String(d.name || ""),
        principal: String(d.principal || ""),
        source: String(d.source || ""),
        relayDeviceId: d.relay_device_id ? String(d.relay_device_id) : null,
        boundToRelay: d.bound_to_relay === true
      };
    });
  }

  /* 设备-员工绑定（device-binding-ui）：PUT/DELETE 既有绑定端点。
     agentId 一律不可变 Agent ID（页面下拉 value 即 ID，绝不按名
     猜）；spaceId 为页面所知员工所属 Space 的预期值，服务端以
     员工实际 Space 为准校验，不符回 422
     device_binding_space_mismatch（跨 Space 拒绝），错误码原样
     透传、调用方明示。绑定本身不是设备在线信号，成功不代表
     设备在线。返回只含 device 公开字段/绑定结果，不回 secret。 */
  function bindDeviceEmployee(deviceId, agentId, spaceId) {
    var dev = String(deviceId || "").trim();
    var agent = String(agentId || "").trim();
    if (!dev || !agent) {
      return Promise.reject(err("validation_error",
        "缺少设备 ID 或员工 ID，不能绑定"));
    }
    var body = {};
    if (spaceId !== undefined && spaceId !== null) {
      body.space_id = String(spaceId);
    }
    return request("/v1/cross-device/devices/" + enc(dev) +
      "/employee-bindings/" + enc(agent),
      { method: "PUT", body: body }).then(function (d) {
      d = d || {};
      var b = d.binding || {};
      return {
        device: d.device || null,
        binding: {
          agentId: String(b.agent_id || agent),
          spaceId: String(b.space_id || "")
        },
        alreadyBound: d.already_bound === true,
        auditRecorded: d.audit_recorded === true
      };
    });
  }
  /* 解绑幂等：无此绑定 removed=false 不报错，调用方如实明示；
     已撤销设备也可解绑清理。 */
  function unbindDeviceEmployee(deviceId, agentId) {
    var dev = String(deviceId || "").trim();
    var agent = String(agentId || "").trim();
    if (!dev || !agent) {
      return Promise.reject(err("validation_error",
        "缺少设备 ID 或员工 ID，不能解绑"));
    }
    return request("/v1/cross-device/devices/" + enc(dev) +
      "/employee-bindings/" + enc(agent),
      { method: "DELETE" }).then(function (d) {
      d = d || {};
      return {
        device: d.device || null,
        removed: d.removed === true,
        auditRecorded: d.audit_recorded === true
      };
    });
  }

  /* ===== realfix-D：E 线 avatar_state SSE（fetch 流，鉴权走请求头，
     令牌不进 URL；先 snapshot 对齐再 changed。close() 真断开，
     页面 visibilitychange 隐藏时 close、可见时重连拿新快照，
     隐藏页不轮询不重复渲染。断线自动退避重连（未 close 时）。 ===== */
  /* mascot13b：缺材料补齐入口。POST /v1/a2b/tasks/{id}/material-supplied
     （后端 resolve_missing_material）：真在等材料回 material_supplied
     并发 unblocked 解除受阻；没在等回 not_waiting、不发事件——调用方
     必须把 not_waiting 明示给用户，不冒充补齐成功。botId 为当前员工
     id，记录当时没带 bot_id 时靠它归属解除事件。 */
  function supplyMaterial(taskId, botId) {
    return request("/v1/a2b/tasks/" + enc(needId(taskId, "任务 ID")) +
      "/material-supplied",
      { method: "POST", body: { bot_id: String(botId || "") } });
  }
  function avatarSnapshot() {
    return request("/v1/avatar-state/snapshot").then(function (d) {
      /* mascot-jarvis00：本体项（bot_id=jarvis）与员工同路下发，
         页面 applyAvatarItem 按 id 路由到 JARVIS_STAGE。 */
      var items = ((d && d.employees) || []).slice();
      if (d && d.jarvis) items.push(d.jarvis);
      return { seq: Number((d && d.seq) || 0),
               employees: items.map(mapAvatarItem).filter(Boolean) };
    });
  }
  function mapAvatarItem(x) {
    if (!x || !(x.bot_id || x.agent_id)) return null;
    return { botId: String(x.bot_id || x.agent_id), state: String(x.state || "offline"),
             labelZh: String(x.label_zh || x.label || ""), locked: !!x.locked,
             seq: Number(x.seq || x.last_seq || 0), tasks: x.tasks || {},
             /* F4：协作活动/等待/受阻详情真透传，不在前端推导 */
             activity: (x.activity && typeof x.activity === "object") ? x.activity : null,
             detail: (x.detail && typeof x.detail === "object") ? x.detail : {},
             blockedTasks: Array.isArray(x.blocked_tasks) ? x.blocked_tasks : [],
             waitingTasks: Array.isArray(x.waiting_tasks) ? x.waiting_tasks : [] };
  }
  function connectAvatarSSE(onEvent, onError) {
    var closed = false, ctl = null, retryMs = 1000, lastSeq = -1;
    function emit(evt) {
      if (!evt || typeof evt !== "object") return;
      if (evt.type === "avatar_state.snapshot") {
        lastSeq = Number(evt.seq || 0);
        var items = (evt.employees || []).slice();
        if (evt.jarvis) items.push(evt.jarvis);
        onEvent({ type: "snapshot", seq: lastSeq,
                  employees: items.map(mapAvatarItem).filter(Boolean) });
      } else if (evt.employee) {
        var item = mapAvatarItem(evt.employee);
        if (!item) return;
        if (item.seq && item.seq < lastSeq) return; /* 乱序旧帧丢弃 */
        if (item.seq) lastSeq = item.seq;
        onEvent({ type: "changed", seq: lastSeq, employee: item });
      }
    }
    function attempt() {
      if (closed) return;
      ctl = (typeof AbortController !== "undefined") ? new AbortController() : null;
      var headers = { "Accept": "text/event-stream" };
      if (token) headers["Authorization"] = "Bearer " + token;
      fetch(apiBase + "/v1/avatar-state/stream", {
        headers: headers, credentials: "same-origin",
        signal: ctl ? ctl.signal : undefined
      }).then(function (resp) {
        if (!resp.ok || !resp.body || !resp.body.getReader) {
          return resp.text().then(function (t) { throw parseError(resp.status, t); });
        }
        retryMs = 1000;
        var reader = resp.body.getReader(), decoder = new TextDecoder("utf-8"), buf = "";
        function handleFrame(frame) {
          frame.split("\n").forEach(function (line) {
            line = line.trim();
            if (line.indexOf("data:") !== 0) return;
            try { emit(JSON.parse(line.slice(5).trim())); } catch (e) { /* 心跳/坏帧忽略 */ }
          });
        }
        function pump() {
          return reader.read().then(function (r) {
            if (closed) return;
            if (r.done) throw err("stream_closed", "状态流已断开");
            buf += decoder.decode(r.value, { stream: true });
            buf = drainSSE(buf, handleFrame, false);
            checkSSEBuf(buf, reader);
            return pump();
          });
        }
        return pump();
      }).catch(function (e) {
        if (closed) return;
        if (e && e.status === 401) { token = null; }
        if (onError) onError(e);
        var wait = retryMs; retryMs = Math.min(retryMs * 2, 15000);
        setTimeout(function () {
          if (closed) return;
          if (!token) connect().then(attempt, function () { attempt(); });
          else attempt();
        }, wait);
      });
    }
    if (!token) connect().then(attempt, function (e) { if (onError) onError(e); attempt(); });
    else attempt();
    return { close: function () { closed = true; if (ctl) ctl.abort(); } };
  }


  /* ===== G1 Bot 操作台：任务台账 / ops 接管观察 / 桌面会话（真接口） =====
     任务走 /v1/tasks 台账（七态）；接管/释放/观察/回放走 /v1/ops
     （owner-only，ops 锁定返回 423，错误原样抛给页面诚实显示）；
     电脑走 /v1/desktop-control（截图只回哈希不回画面，页面明示）。 */
  function mapLedgerTask(t) {
    if (!t || !(t.task_id || t.id)) return null;
    var asg = (t.assignee && typeof t.assignee === "object") ? t.assignee : {};
    return {
      id: String(t.task_id || t.id), title: String(t.title || t.name || ""),
      description: String(t.description || ""), status: String(t.status || ""),
      assigneeId: String(asg.id || t.assignee_id || ""),
      assigneeName: String(asg.name || t.assignee_name || ""),
      artifacts: Array.isArray(t.artifacts) ? t.artifacts : [],
      error: t.error ? String(t.error) : "",
      humanHold: !!t.human_hold, attemptCount: Number(t.attempt_count || 0),
      createdAt: t.created_at || null, startedAt: t.started_at || null,
      completedAt: t.completed_at || null, updatedAt: t.updated_at || null
    };
  }
  function mapLedgerStep(s) {
    if (!s) return null;
    return {
      stepId: String(s.step_id || ""), stepKey: String(s.step_key || ""),
      seq: Number(s.seq || 0), name: String(s.name || ""),
      status: String(s.status || ""),
      artifacts: Array.isArray(s.artifacts) ? s.artifacts : [],
      error: s.error ? String(s.error) : ""
    };
  }
  function mapLedgerRun(r) {
    if (!r) return null;
    var actor = (r.actor && typeof r.actor === "object") ? r.actor : {};
    return {
      runId: String(r.run_id || ""), event: String(r.event || ""),
      statusFrom: String(r.status_from || ""), statusTo: String(r.status_to || ""),
      actorType: String(actor.type || ""), actorId: String(actor.id || ""),
      reason: r.reason ? String(r.reason) : "",
      error: r.error ? String(r.error) : "",
      detail: (r.detail && typeof r.detail === "object") ? r.detail : {},
      at: r.at || null
    };
  }
  /* 台账负责人 id 口径:点名派活存员工名、agent 派活存 agent id
     (task_ledger._resolve_assignee),故按 id 与名字双查合并去重。 */
  function listBotTasks(agentId, agentName) {
    var keys = [String(agentId || "")];
    if (agentName && String(agentName) !== keys[0]) keys.push(String(agentName));
    return Promise.all(keys.map(function (k) {
      return request("/v1/tasks?limit=50&assignee_id=" + enc(k)).then(function (d) {
        return ((d && (d.items || d.tasks)) || []).map(mapLedgerTask).filter(Boolean);
      });
    })).then(function (lists) {
      var seen = {}, out = [];
      lists.forEach(function (l) { l.forEach(function (t) {
        if (!seen[t.id]) { seen[t.id] = 1; out.push(t); } }); });
      return out;
    });
  }
  function getTaskDetail(taskId) {
    return request("/v1/tasks/" + enc(taskId) + "?run_limit=50").then(function (d) {
      var task = mapLedgerTask(d);
      if (!task) throw err("bad_response", "后端任务详情响应缺少任务记录");
      task.steps = ((d && d.steps) || []).map(mapLedgerStep).filter(Boolean);
      task.runs = ((d && d.runs) || []).map(mapLedgerRun).filter(Boolean);
      return task;
    });
  }
  /* 停止当前任务 = 台账批量改状态 cancelled（真写入，逐条结果汇总） */
  function cancelTask(taskId) {
    return request("/v1/tasks/batch", { method: "POST",
      body: { task_ids: [String(taskId)], action: "set_status", status: "cancelled" } })
      .then(function (d) {
        var results = (d && d.results) || [];
        var mine = results.filter(function (r) { return String(r.task_id) === String(taskId); })[0];
        if (!mine || mine.status !== "ok") {
          throw err("cancel_failed", "停止未写入台账：" + ((mine && mine.status) || "无结果"));
        }
        return { taskId: String(taskId), status: "cancelled" };
      });
  }
  function observeBot(botId) {
    return request("/v1/ops/bots/" + enc(botId) + "/observe").then(function (d) {
      return {
        botId: String((d && d.bot_id) || botId),
        state: (d && d.state) || null,
        currentItemId: (d && d.current_item_id) || null,
        takenOver: !!(d && d.taken_over),
        dispatchBlocked: !!(d && d.dispatch_blocked),
        recentActivity: ((d && d.recent_activity) || []).map(function (a) {
          return { eventType: String(a.event_type || ""), outcome: String(a.outcome || ""),
                   timestamp: a.timestamp || null,
                   correlationId: a.correlation_id ? String(a.correlation_id) : "" };
        })
      };
    });
  }
  function takeoverBot(botId) {
    return request("/v1/ops/bots/" + enc(botId) + "/takeover", { method: "POST", body: {} })
      .then(function (d) { return { takenOver: !!(d && d.taken_over),
        dispatchBlocked: !!(d && d.dispatch_blocked) }; });
  }
  function releaseBot(botId) {
    return request("/v1/ops/bots/" + enc(botId) + "/release", { method: "POST", body: {} })
      .then(function (d) { return { takenOver: !!(d && d.taken_over),
        released: !!(d && d.released),
        dispatchBlocked: !!(d && d.dispatch_blocked) }; });
  }
  function replayTask(taskId) {
    return request("/v1/ops/replay/" + enc(taskId)).then(function (d) {
      return { taskId: String((d && d.task_id) || taskId),
        steps: ((d && d.steps) || []).map(function (s) {
          return { step: Number(s.step || 0), eventType: String(s.event_type || ""),
                   outcome: String(s.outcome || ""), timestamp: s.timestamp || null,
                   principal: s.principal ? String(s.principal) : "" };
        }) };
    });
  }
  function mapDesktopSession(s) {
    if (!s || !s.session_id) return null;
    return { sessionId: String(s.session_id), botKey: String(s.bot_key || ""),
      actor: String(s.actor || ""), status: String(s.status || ""),
      paused: !!s.paused, holder: s.holder ? String(s.holder) : "",
      pendingApprovalId: s.pending_approval_id ? String(s.pending_approval_id) : "",
      desktopBackend: String(s.desktop_backend || ""),
      desktopBackendReal: !!s.desktop_backend_real,
      browserBackend: String(s.browser_backend || ""),
      browserBackendReal: !!s.browser_backend_real };
  }
  /* 带鉴权二进制请求（画面帧/成果下载）：window.open 带不了 token，
     一律 fetch blob -> objectURL；401 换会话重试一次（同 request）。 */
  function requestBlob(path, opts) {
    opts = opts || {};
    function once() {
      return rawFetch(path, { method: opts.method, body: opts.body, timeoutMs: 60000 }, 60000).then(function (resp) {
        if (!resp.ok) {
          return readText(resp).then(function (text) {
            throw parseError(resp.status, text); });
        }
        var cd = resp.headers.get("content-disposition") || "";
        var fm = /filename="?([^";]+)"?/.exec(cd);
        return resp.blob().then(function (blob) {
          if (resp.__jarvisDone) resp.__jarvisDone();
          if (fm) blob.__filename = fm[1];
          return blob;
        }, function (e) {
          if (resp.__jarvisMapAbort) resp.__jarvisMapAbort(e);
          throw e;
        });
      });
    }
    if (!token) return connect().then(once);
    return once().catch(function (e) {
      if (e && e.status === 401) { token = null; return connect().then(once); }
      throw e;
    });
  }
  function blobUrl(path) {
    return requestBlob(path).then(function (blob) {
      return URL.createObjectURL(blob); });
  }
  /* H1 per-bot 电脑汇总：桌面会话 + 真浏览器状态 + 终端诚实态 */
  function computerSummary(botId) {
    return request("/v1/desktop-control/bots/" + enc(botId) + "/computer")
      .then(function (d) {
        var b = (d && d.browser) || {};
        var t = (d && d.terminal) || {};
        return { botKey: String((d && d.bot_key) || botId),
          sessions: ((d && d.desktop_sessions) || []).map(mapDesktopSession).filter(Boolean),
          browser: { started: !!b.started, url: String(b.url || ""),
            title: String(b.title || ""), real: !!b.real,
            kind: String(b.kind || ""), error: String(b.error || "") },
          terminal: { connected: !!t.connected, enabled: !!t.enabled,
            approvalRequired: t.approval_required !== false,
            flagEnv: String(t.flag_env || ""),
            sessions: Array.isArray(t.sessions) ? t.sessions : [],
            reason: String(t.reason || "") } };
      });
  }
  function startDesktopSession(botId) {
    return request("/v1/desktop-control/sessions", { method: "POST",
      body: { bot_key: String(botId), actor: String(botId) } })
      .then(function (d) { return mapDesktopSession(d && d.session); });
  }
  function desktopScreenUrl(sessionId) {
    return blobUrl("/v1/desktop-control/sessions/" + enc(sessionId) + "/screen");
  }
  function browserNavigate(botId, url) {
    return request("/v1/desktop-control/bots/" + enc(botId) + "/browser/navigate",
      { method: "POST", body: { url: String(url || "") }, timeoutMs: 45000 })
      .then(function (d) { return (d && d.browser) || {}; });
  }
  function browserClose(botId) {
    return request("/v1/desktop-control/bots/" + enc(botId) + "/browser/close",
      { method: "POST", body: {} })
      .then(function (d) { return { closed: !!(d && d.closed),
        browser: (d && d.browser) || {} }; });
  }
  function browserScreenUrl(botId) {
    return blobUrl("/v1/desktop-control/bots/" + enc(botId) + "/browser/screen");
  }
  /* 画面流契约：SSE 真帧（event: frame, data_b64）；无真画面后端 409，
     前端轮询 /screen 亦可。EventSource 带不了鉴权头时以轮询为准。 */
  function desktopScreenStreamPath(sessionId) {
    return "/v1/desktop-control/sessions/" + enc(sessionId) + "/screen/stream";
  }
  function browserScreenStreamPath(botId) {
    return "/v1/desktop-control/bots/" + enc(botId) + "/browser/screen/stream";
  }
  /* per-bot 终端：flag 默认关；命令无 approvalId 只建待批单不执行 */
  function terminalState(botId) {
    return request("/v1/desktop-control/bots/" + enc(botId) + "/terminal")
      .then(function (d) { return (d && d.terminal) || {}; });
  }
  function terminalStart(botId) {
    return request("/v1/desktop-control/bots/" + enc(botId) + "/terminal/sessions",
      { method: "POST", body: {} })
      .then(function (d) { return (d && d.session) || null; });
  }
  function terminalCommand(botId, sessionId, command, approvalId) {
    return request("/v1/desktop-control/bots/" + enc(botId) +
      "/terminal/sessions/" + enc(sessionId) + "/commands",
      { method: "POST", body: { command: String(command || ""),
        approval_id: String(approvalId || "") }, timeoutMs: 45000 });
  }
  function terminalClose(botId, sessionId) {
    return request("/v1/desktop-control/bots/" + enc(botId) +
      "/terminal/sessions/" + enc(sessionId) + "/close",
      { method: "POST", body: {} })
      .then(function (d) { return (d && d.session) || null; });
  }
  /* 成果文件：path 走既有 /v1/files 真接口（下载 blob / 文本查看） */
  function artifactDownloadUrl(path) {
    return blobUrl("/v1/files/download?path=" + enc(path));
  }
  function artifactText(path) {
    return request("/v1/files/content?path=" + enc(path)).then(function (d) {
      return { path: String((d && d.path) || path),
        size: Number((d && d.size) || 0),
        content: String((d && d.content) || "") };
    });
  }
  function desktopStatus() {
    return request("/v1/desktop-control/status").then(function (d) {
      return { heldByOther: (d && d.desktop_held_by_other) || null,
        sessions: ((d && d.sessions) || []).map(mapDesktopSession).filter(Boolean) };
    });
  }
  function desktopSessionControl(sessionId, action) {
    if (["pause", "resume", "close"].indexOf(action) < 0) {
      return Promise.reject(err("bad_action", "未知桌面会话动作：" + action));
    }
    return request("/v1/desktop-control/sessions/" + enc(sessionId) + "/" + action,
      { method: "POST", body: {} }).then(function (d) {
        return mapDesktopSession(d && d.session);
      });
  }


  /* ===== pages35 核销补接（35页迁移）：例行/提醒/收件箱+通知/治理/验证 =====
     后端均为既有 /v1 路由（routines/reminders/inbox/a2a/governance/verification），
     本段只补 2.0 adapter 接线，不删旧 API、不改后端契约。页面只调下列函数，
     不得在 index.html 写后端路径（单接缝纪律）。 */
  function needId(v, label) {
    var s = String(v == null ? "" : v).trim();
    if (!s) throw err("validation_error", label + "不能为空");
    return s;
  }
  /* 例行程序（旧 routines 页核心操作） */
  function listRoutines() { return request("/v1/routines"); }
  function routinesSummary() { return request("/v1/routines/summary"); }
  /* Space 归属（frontend-space-id）：body.space_id 给定非空才传，
     服务端验 membership；全部空间/无 Space（undefined/""/null）
     一律不传该键，保持全局旧行为，不静默绑任一 Space。 */
  function withSpaceId(body) {
    var b = {};
    var src = body || {};
    Object.keys(src).forEach(function (k) { b[k] = src[k]; });
    if (b.space_id) b.space_id = String(b.space_id);
    else delete b.space_id;
    return b;
  }
  function createRoutine(body) {
    return request("/v1/routines", { method: "POST", body: withSpaceId(body) });
  }
  function updateRoutine(routineId, body) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")),
      { method: "PATCH", body: body || {} });
  }
  function setRoutineEnabled(routineId, enabled) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")) +
      (enabled ? "/enable" : "/disable"), { method: "POST", body: {} });
  }
  function runRoutine(routineId) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")) + "/run",
      { method: "POST", body: {} });
  }
  function skipNextRoutine(routineId) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")) + "/skip-next",
      { method: "POST", body: {} });
  }
  function deleteRoutine(routineId) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")),
      { method: "DELETE" });
  }
  function routineRuns(routineId) {
    return request("/v1/routines/" + enc(needId(routineId, "例行程序 ID")) + "/runs");
  }
  function setRoutinesPauseAll(paused) {
    return request("/v1/routines/settings/pause-all",
      { method: "POST", body: { paused: !!paused } });
  }
  /* 提醒/待办（旧 Reminders 页核心操作） */
  function listReminders(includeCancelled) {
    return request("/v1/reminders" + (includeCancelled ? "?include_cancelled=true" : ""));
  }
  function pendingReminders() { return request("/v1/reminders/pending"); }
  function createReminder(body) {
    return request("/v1/reminders", { method: "POST", body: withSpaceId(body) });
  }
  function updateReminder(reminderId, body) {
    return request("/v1/reminders/" + enc(needId(reminderId, "提醒 ID")),
      { method: "PATCH", body: body || {} });
  }
  function deleteReminder(reminderId) {
    return request("/v1/reminders/" + enc(needId(reminderId, "提醒 ID")),
      { method: "DELETE" });
  }
  /* 收件箱 + 通知合并（旧 inbox/Notifications 两页合一新家） */
  function listInbox(opts) {
    opts = opts || {};
    var q = [];
    if (opts.channel) q.push("channel=" + enc(opts.channel));
    if (opts.source) q.push("source=" + enc(opts.source));
    q.push("limit=" + (Number(opts.limit) || 50));
    q.push("offset=" + (Number(opts.offset) || 0));
    return request("/v1/inbox/messages?" + q.join("&"));
  }
  function inboxSummary() { return request("/v1/inbox/summary"); }
  function markInboxRead(messageId) {
    return request("/v1/inbox/messages/" + enc(needId(messageId, "消息 ID")) + "/read",
      { method: "POST", body: {} });
  }
  function listNotifications(onlyUnacked) {
    return request("/v1/a2a/notifications?only_unacked=" + (onlyUnacked ? "true" : "false"));
  }
  function ackNotification(noticeId) {
    return request("/v1/a2a/notifications/" + enc(needId(noticeId, "通知 ID")) + "/ack",
      { method: "POST", body: {} });
  }
  function ackAllNotifications() {
    return request("/v1/a2a/notifications/ack-all", { method: "POST", body: {} });
  }
  function deleteNotification(noticeId) {
    return request("/v1/a2a/notifications/" + enc(needId(noticeId, "通知 ID")),
      { method: "DELETE" });
  }
  /* 系统推送（Web Push，手表第 1 档前置①）：后端契约 src/gateway/push.py。
     总开关默认关——关着时 vapid-key 回 409、订阅登记被拒，先开开关
     再订阅。页面只拿公钥与计数，VAPID 私钥/他人订阅永不回页面。 */
  function pushStatus() {
    return request("/v1/push/status").then(function (d) {
      d = d || {};
      return {
        enabled: d.enabled === true,
        subscriptionsHere: d.subscriptions_here != null ? Number(d.subscriptions_here) : null,
        subscriptionsTotal: d.subscriptions_total != null ? Number(d.subscriptions_total) : null,
        vapidPublicKey: d.vapid_public_key ? String(d.vapid_public_key) : "",
        note: d.note ? String(d.note) : ""
      };
    });
  }
  function pushVapidKey() {
    return request("/v1/push/vapid-key").then(function (d) {
      var key = d && d.public_key ? String(d.public_key) : "";
      if (!key) throw err("bad_response", "后端没有返回推送公钥（public_key 缺失）");
      return { publicKey: key };
    });
  }
  function setPushEnabled(enabled) {
    return request("/v1/push/enabled",
      { method: "POST", body: { enabled: !!enabled } }).then(function (d) {
        d = d || {};
        return { enabled: d.enabled === true,
                 subscriptions: d.subscriptions != null ? Number(d.subscriptions) : null };
      });
  }
  /* 登记本机浏览器订阅：只发 endpoint + keys 两字段（PushSubscription
     的 expirationTime 等不发）；本地先校验，坏订阅不发请求冒充登记。 */
  function registerPushSubscription(sub) {
    var endpoint = sub && sub.endpoint ? String(sub.endpoint).trim() : "";
    var keys = (sub && sub.keys) || {};
    var p256dh = keys.p256dh ? String(keys.p256dh).trim() : "";
    var auth = keys.auth ? String(keys.auth).trim() : "";
    if (endpoint.indexOf("https://") !== 0 || !p256dh || !auth) {
      return Promise.reject(err("validation_error",
        "订阅不完整：需要 https endpoint 与 keys.p256dh / keys.auth，未向后端登记"));
    }
    return request("/v1/push/subscriptions", {
      method: "POST",
      body: { endpoint: endpoint, keys: { p256dh: p256dh, auth: auth } }
    }).then(function (d) {
      d = d || {};
      return { subscriptions: d.subscriptions != null ? Number(d.subscriptions) : null };
    });
  }
  function unregisterPushSubscription(endpoint) {
    var ep = endpoint ? String(endpoint).trim() : "";
    if (!ep) {
      return Promise.reject(err("validation_error",
        "缺少订阅 endpoint，未向后端注销"));
    }
    return request("/v1/push/subscriptions",
      { method: "DELETE", body: { endpoint: ep } }).then(function (d) {
        d = d || {};
        return { removed: d.removed != null ? Number(d.removed) : null };
      });
  }
  function sendPushTest() {
    return request("/v1/push/test", { method: "POST", body: {} })
      .then(function (d) {
        d = d || {};
        return {
          sent: d.sent != null ? Number(d.sent) : 0,
          failed: d.failed != null ? Number(d.failed) : 0,
          reason: d.reason ? String(d.reason) : "",
          expiredRemoved: d.expired_removed != null ? Number(d.expired_removed) : 0
        };
      });
  }
  /* 治理面（旧 governance 页：全局暂停/急停/工具名单/认领；后端 owner 门） */
  function governanceStatus() { return request("/v1/governance/control/status"); }
  function governancePause(body) {
    return request("/v1/governance/control/pause", { method: "POST", body: body || {} });
  }
  function governanceResume(body) {
    return request("/v1/governance/control/resume", { method: "POST", body: body || {} });
  }
  function governanceEmergencyStop(reason) {
    return request("/v1/governance/control/emergency-stop",
      { method: "POST", body: { reason: String(reason || "") } });
  }
  function governanceEmergencyStopClear() {
    return request("/v1/governance/control/emergency-stop/clear",
      { method: "POST", body: {} });
  }
  function governanceClaims() { return request("/v1/governance/claims"); }
  function toolWhitelist(botKey) {
    return request("/v1/governance/tool-whitelist/" + enc(needId(botKey, "员工标识")));
  }
  function grantTool(botKey, toolName) {
    return request("/v1/governance/tool-whitelist/grant",
      { method: "POST", body: { bot_key: needId(botKey, "员工标识"), tool_name: needId(toolName, "工具名") } });
  }
  function revokeTool(botKey, toolName) {
    return request("/v1/governance/tool-whitelist/revoke",
      { method: "POST", body: { bot_key: needId(botKey, "员工标识"), tool_name: needId(toolName, "工具名") } });
  }
  /* 验证交付（旧 verification 页：清单 + 人工打勾，失败证据不可覆盖由后端 409） */
  function verificationChecklist(runId) {
    return request("/v1/verification/checklist?run_id=" + enc(needId(runId, "run_id")));
  }
  function checkVerificationItem(runId, itemId, comment) {
    return request("/v1/verification/checklist/" + enc(needId(itemId, "清单条目 ID")) + "/check",
      { method: "POST", body: { run_id: needId(runId, "run_id"), comment: String(comment || "") } });
  }


  /* ===== pages35b 核销补接：能力中心/记忆/知识/文件/关于/系统状态 =====
     后端均为既有 /v1 路由，本段只补 adapter 接线，不删旧 API、不改后端。
     高危/确认类（技能启用风险确认、记忆遗忘、文档删除）只透传后端门，
     页面小卡只做只读查看，不冒充表单/确认流程完成。 */
  function qsOf(pairs) {
    var q = pairs.filter(function (p) { return p[1] !== undefined && p[1] !== null && p[1] !== ""; })
      .map(function (p) { return p[0] + "=" + enc(p[1]); });
    return q.length ? "?" + q.join("&") : "";
  }
  /* 能力中心（旧 CapabilityCenter：技能/技能库/绑定/插件） */
  function listSkills(opts) {
    opts = opts || {};
    return request("/v1/skills" + qsOf([["q", opts.q], ["category", opts.category], ["source_tier", opts.sourceTier]]));
  }
  function skillLibraryCatalog() { return request("/v1/skills/library/catalog"); }
  function skillLibraryCategories() { return request("/v1/skills/library/categories"); }
  function skillLibraryUsage() { return request("/v1/skills/library/usage"); }
  function listSkillBindings(employee) {
    return request("/v1/skills/bindings" + qsOf([["employee", employee]]));
  }
  function skillBindings(skillId) {
    return request("/v1/skills/" + enc(needId(skillId, "技能 ID")) + "/bindings");
  }
  function setSkillEnabled(skillId, enabled, confirmBody) {
    return request("/v1/skills/" + enc(needId(skillId, "技能 ID")) + (enabled ? "/enable" : "/disable"),
      { method: "POST", body: confirmBody || {} });
  }
  function bindSkill(skillId, employee) {
    return request("/v1/skills/" + enc(needId(skillId, "技能 ID")) + "/bind",
      { method: "POST", body: { employee: needId(employee, "员工名") } });
  }
  function unbindSkill(skillId, employee) {
    return request("/v1/skills/" + enc(needId(skillId, "技能 ID")) + "/bind/" + enc(needId(employee, "员工名")),
      { method: "DELETE" });
  }
  function skillAudit(skillId, limit) {
    return request("/v1/skills/" + enc(needId(skillId, "技能 ID")) + "/audit?limit=" + (Number(limit) || 50));
  }
  function listPlugins() { return request("/v1/plugins"); }
  /* 记忆（旧 Memory：条目/搜索/分层/决定/导出/遗忘） */
  function listMemoryEntries(opts) {
    opts = opts || {};
    return request("/v1/memory/entries" + qsOf([["scope", opts.scope], ["q", opts.q],
      ["limit", opts.limit], ["offset", opts.offset], ["space_id", opts.spaceId]]));
  }
  function searchMemory(query, limit) {
    return request("/v1/memory/search?q=" + enc(needId(query, "搜索词")) + "&limit=" + (Number(limit) || 5));
  }
  function memoryLayers() { return request("/v1/memory/layers"); }
  function listMemoryDecisions(botId) {
    return request("/v1/memory/decisions" + qsOf([["bot_id", botId]]));
  }
  function exportMemory(format, scope) {
    return request("/v1/memory/export",
      { method: "POST", body: { format: format || "json", scope: scope || "self" } });
  }
  function deleteMemoryEntry(entryId) {
    return request("/v1/memory/entries/" + enc(needId(entryId, "记忆条目 ID")), { method: "DELETE" });
  }
  /* 知识中心（旧 Knowledge：状态/文档/检索/删除 + 企业知识） */
  function knowledgeStatus() { return request("/v1/knowledge/status"); }
  function listKnowledgeDocuments(limit, offset) {
    return request("/v1/knowledge/documents?limit=" + (Number(limit) || 50) + "&offset=" + (Number(offset) || 0));
  }
  function searchKnowledge(query, topK) {
    return request("/v1/knowledge/search",
      { method: "POST", body: { query: needId(query, "检索问题"), top_k: Number(topK) || 4 } });
  }
  function deleteKnowledgeDocument(documentId) {
    return request("/v1/knowledge/documents/" + enc(needId(documentId, "文档 ID")), { method: "DELETE" });
  }
  function knowledgeEnterpriseStatus() { return request("/v1/knowledge/enterprise/status"); }
  function listEnterpriseDocuments(opts) {
    opts = opts || {};
    return request("/v1/knowledge/enterprise/documents" + qsOf([["q", opts.q],
      ["category_id", opts.categoryId], ["limit", opts.limit], ["offset", opts.offset]]));
  }
  function expiringEnterpriseDocuments(days, limit) {
    return request("/v1/knowledge/enterprise/expiring?days=" + (Number(days) || 30) + "&limit=" + (Number(limit) || 100));
  }
  /* 文件（旧 Files：目录浏览/搜索/三库搜索；上传已有 uploadFile）。
     Space 文件区：list 响应 scope.spaces 下发服务端推导的共享/私有区
     入口（shared_path/private_path），前端只消费不自造路径；后续
     list/read/download/upload 一律回填逻辑路径 spaces/...，服务端
     验 membership（非成员中性 404、viewer 共享区只读 403）。 */
  function listFiles(path) {
    return request("/v1/files" + qsOf([["path", path]]));
  }
  function readFileContent(path) {
    return request("/v1/files/content?path=" + enc(needId(path, "文件路径")));
  }
  function downloadFile(path) {
    return requestBlob("/v1/files/download?path=" + enc(needId(path, "文件路径")));
  }
  function searchFiles(query, limit, spaceId) {
    var qs = "/v1/files/search?q=" + enc(needId(query, "搜索词")) + "&limit=" + (Number(limit) || 60);
    if (spaceId) qs += "&space_id=" + enc(spaceId);
    return request(qs);
  }
  function searchAllFiles(query, limit, spaceId) {
    var qs = "/v1/files/search-all?q=" + enc(needId(query, "搜索词")) + "&limit=" + (Number(limit) || 60);
    if (spaceId) qs += "&space_id=" + enc(spaceId);
    return request(qs);
  }
  /* 关于与隐私（旧 About：版本/许可证 + 出站清单） */
  function aboutInfo() { return request("/v1/about"); }
  function networkEgress() { return request("/v1/network/egress"); }
  /* 系统状态（旧 SystemDiagnostics：宿主健康 + 身份总览） */
  function systemHealth() { return request("/v1/system/health"); }
  function identitySummary() { return request("/v1/identity/summary"); }
  function identityPrincipals() { return request("/v1/identity/principals"); }
  function identityPermissions() { return request("/v1/identity/permissions"); }

  /* ===== pages35c 核销补接：余10页 =====
     connections/ops/Allowlist/Backup/SharedThreads/Support/MyData/
     Operations/Overview/SelfModReview。后端均为既有 /v1 路由
     （connection_center/ops_console/host_command_allowlist/a2a backup/
     shared_threads/support_api/data_portability+account_erasure/
     dashboard+observability+health/roster/selfmod），零后端改动、
     零 API 删除、旧入口保留。高危类（撤销连接、恢复备份、删除我的
     数据、自改批准/回滚、白名单写入）只透传后端门（confirm/owner），
     页面小卡只做只读查看，不冒充表单/确认流程完成。ZIP/CSV 下载面
     （accounts/export/all、ops/ledger/export）request 只解析 JSON，
     本轮不硬接，留待下载面。 */
  /* 连接中心（旧 connections：详情/OAuth/撤销/可见员工/token 连接；
     列表 loadConnections、MCP createMcpServer 已有） */
  function connectionDetail(serviceId, spaceId) {
    return request("/v1/connection-center/" + enc(needId(serviceId, "服务 ID")) + spaceQs(spaceId));
  }
  function startConnectionOAuth(serviceId, redirectUri, scopes, ownership) {
    var body = putOwnership({ redirect_uri: needId(redirectUri, "回调地址"),
      scopes: scopes || null }, ownership);
    return request("/v1/connection-center/" + enc(needId(serviceId, "服务 ID")) + "/oauth/start",
      { method: "POST", body: body });
  }
  function revokeConnection(serviceId, spaceId) {
    var body = spaceId === undefined ? {} : { space_id: spaceId };
    return request("/v1/connection-center/" + enc(needId(serviceId, "服务 ID")) + "/revoke",
      { method: "POST", body: body });
  }
  function setConnectionVisibleBots(serviceId, visibleBots, spaceId) {
    var body = { visible_bots: Array.isArray(visibleBots) ? visibleBots : [] };
    if (spaceId !== undefined) body.space_id = spaceId;
    return request("/v1/connection-center/" + enc(needId(serviceId, "服务 ID")) + "/visible-bots",
      { method: "PUT", body: body });
  }
  function setConnectionOwnership(serviceId, ownership, visibleSpaceId) {
    /* 改绑/解绑归属（spaceId ""=解绑回 global_legacy），不触凭据值；
       visibleSpaceId 给定时他 Space 条目中性 404、零副作用。 */
    var body = putOwnership({}, ownership || {});
    var qs = (visibleSpaceId === undefined || visibleSpaceId === null) ? ""
      : "?visible_space_id=" + enc(visibleSpaceId);
    return request("/v1/connection-center/" + enc(needId(serviceId, "服务 ID")) + "/ownership" + qs,
      { method: "PUT", body: body });
  }
  function runTestField(body) {
    return request("/v1/connection-center/test-field/run",
      { method: "POST", body: body || {} });
  }
  function testFieldRuns(limit) {
    return request("/v1/connection-center/test-field/runs?limit=" +
      enc(limit || 10));
  }
  function driveFiles(opts) {
    opts = opts || {};
    var qs = "?page_size=" + enc(opts.pageSize || 20);
    if (opts.botId) qs += "&bot_id=" + enc(opts.botId);
    if (opts.spaceId !== undefined && opts.spaceId !== null)
      qs += "&space_id=" + enc(opts.spaceId);
    return request("/v1/connection-center/google-drive/files" + qs);
  }
  function connectWordpress(body) {
    return request("/v1/connection-center/wordpress/connect", { method: "POST", body: body || {} });
  }
  function connectNotion(body) {
    return request("/v1/connection-center/notion/connect", { method: "POST", body: body || {} });
  }
  function connectSlack(body) {
    return request("/v1/connection-center/slack/connect", { method: "POST", body: body || {} });
  }
  /* 操作台（旧 ops：四数字/舰队/收件箱/单位成本/路由/余额告警/账本/
     日报/token 效率/锁/控制/每助手预算；观察/接管/释放/回放已有） */
  function opsLayer0() { return request("/v1/ops/layer0"); }
  function opsFleet() { return request("/v1/ops/fleet"); }
  function opsInbox() { return request("/v1/ops/inbox"); }
  function opsUnitCost() { return request("/v1/ops/unit-cost"); }
  function opsRouting() { return request("/v1/ops/routing"); }
  function opsBalanceAlerts() { return request("/v1/ops/balance-alerts"); }
  function setOpsBalanceAlert(provider, body) {
    return request("/v1/ops/balance-alerts/" + enc(needId(provider, "供应商")),
      { method: "PUT", body: body || {} });
  }
  function opsLedgerDrilldown(opts) {
    opts = opts || {};
    return request("/v1/ops/ledger/drilldown" + qsOf([["bot", opts.bot], ["task", opts.task],
      ["model", opts.model], ["key_id", opts.keyId], ["since", opts.since], ["until", opts.until]]));
  }
  function opsDailySummary() { return request("/v1/ops/daily-summary"); }
  function opsTokenWeekly() { return request("/v1/ops/token-efficiency/weekly"); }
  function opsTokenRanking() { return request("/v1/ops/token-efficiency/ranking"); }
  function opsLockStatus() { return request("/v1/ops/lock/status"); }
  function opsLock(body) {
    return request("/v1/ops/lock", { method: "POST", body: body || {} });
  }
  function opsUnlock(body) {
    return request("/v1/ops/unlock", { method: "POST", body: body || {} });
  }
  function opsControl(botId, action, amount) {
    return request("/v1/ops/control/" + enc(needId(botId, "员工 ID")),
      { method: "POST", body: { action: needId(action, "控制动作"), amount: amount == null ? null : amount } });
  }
  function employeeBudget(name) {
    return request("/v1/employees/" + enc(needId(name, "员工名")) + "/budget");
  }
  function setEmployeeBudget(name, body) {
    return request("/v1/employees/" + enc(needId(name, "员工名")) + "/budget",
      { method: "PUT", body: body || {} });
  }
  /* 主机命令白名单（旧 Allowlist，owner 专属；写入须 confirm 由后端门校验） */
  function hostAllowlist() { return request("/v1/owner/host-command/allowlist"); }
  function hostAllowlistVersions() { return request("/v1/owner/host-command/allowlist/versions"); }
  function addHostAllowlist(body) {
    return request("/v1/owner/host-command/allowlist", { method: "POST", body: body || {} });
  }
  function replaceHostAllowlist(body) {
    return request("/v1/owner/host-command/allowlist", { method: "PUT", body: body || {} });
  }
  function deleteHostAllowlist(capabilityId, body) {
    /* 后端契约:confirm 是查询参数(非 body),pages35f 实查修复 */
    var confirm = !body || body.confirm !== false;
    return request("/v1/owner/host-command/allowlist/" + enc(needId(capabilityId, "条目 ID"))
      + "?confirm=" + (confirm ? "true" : "false"), { method: "DELETE" });
  }
  function rollbackHostAllowlist(version, confirm) {
    return request("/v1/owner/host-command/allowlist/rollback",
      { method: "POST", body: { version: needId(version, "旧版本"), confirm: !!confirm } });
  }
  /* 备份与恢复（旧 Backup：状态/列表/立即备份/恢复最近/迁移包导出；
     口令只透传后端，不在本文件保存） */
  function backupStatus() { return request("/v1/a2a/backup/status"); }
  function backupList() { return request("/v1/a2a/backup/list"); }
  function backupRunNow() {
    return request("/v1/a2a/backup/run-now", { method: "POST", body: {} });
  }
  function backupRestoreLatest() {
    return request("/v1/a2a/backup/restore-latest", { method: "POST", body: {} });
  }
  function backupExportBundle(passphrase, scope) {
    return request("/v1/accounts/backup/export",
      { method: "POST", body: { scope: scope || "all", passphrase: needId(passphrase, "迁移包口令") } });
  }
  /* 共享话题（旧 SharedThreads：列表/详情/新建/发言/交接） */
  function listSharedThreads() { return request("/v1/threads/shared"); }
  function getSharedThread(threadId) {
    return request("/v1/threads/shared/" + enc(needId(threadId, "话题 ID")));
  }
  function createSharedThread(title, botNames) {
    return request("/v1/threads/shared",
      { method: "POST", body: { title: String(title || ""), bot_names: Array.isArray(botNames) ? botNames : [] } });
  }
  function sendSharedThreadMessage(threadId, botName, text) {
    return request("/v1/threads/" + enc(needId(threadId, "话题 ID")) + "/message",
      { method: "POST", body: { bot_name: needId(botName, "发言员工"), text: needId(text, "发言内容") } });
  }
  function handoffSharedThread(threadId, toBot) {
    return request("/v1/threads/" + enc(needId(threadId, "话题 ID")) + "/handoff",
      { method: "POST", body: { to_bot: needId(toBot, "交接给谁") } });
  }
  /* 反馈与支持（旧 Support：反馈/工单列表/详情/状态/关闭） */
  function submitFeedback(subject, body, category) {
    return request("/v1/support/feedback",
      { method: "POST", body: { subject: needId(subject, "主题"), body: needId(body, "内容"), category: category || "feedback" } });
  }
  function createSupportTicket(body) {
    return request("/v1/support/tickets", { method: "POST", body: body || {} });
  }
  function listSupportTickets() { return request("/v1/support/tickets"); }
  function getSupportTicket(ticketId) {
    return request("/v1/support/tickets/" + enc(needId(ticketId, "工单 ID")));
  }
  function setSupportTicketStatus(ticketId, status) {
    return request("/v1/support/tickets/" + enc(needId(ticketId, "工单 ID")) + "/status",
      { method: "PATCH", body: { status: needId(status, "工单状态") } });
  }
  function closeSupportTicket(ticketId) {
    return request("/v1/support/tickets/" + enc(needId(ticketId, "工单 ID")) + "/close",
      { method: "POST", body: {} });
  }
  /* 我的数据（旧 MyData：导出面/用量规则/聊天导出/删除两段；
     删除预览 dry_run 与确认分开，确认只透传后端门，小卡不触发） */
  function myDataExport() { return request("/v1/a3m/me/export"); }
  function myUsagePolicy() { return request("/v1/a3m/me/usage-policy"); }
  function exportChat(sessionId, format) {
    return request("/v1/chat/export",
      { method: "POST", body: { session_id: sessionId || undefined, format: format || "json" } });
  }
  function deleteMyDataPreview() {
    return request("/v1/accounts/delete-my-data",
      { method: "POST", body: { confirm: true, dry_run: true } });
  }
  function deleteMyDataConfirm() {
    return request("/v1/accounts/delete-my-data",
      { method: "POST", body: { confirm: true, dry_run: false } });
  }
  /* 运行概况（旧 Operations：汇总/分析/指标/告警/规则/就绪） */
  function dashboardSummary() { return request("/v1/dashboard/summary"); }
  function dashboardAnalytics() { return request("/v1/dashboard/analytics"); }
  function systemMetrics() { return request("/v1/metrics"); }
  function listAlerts() { return request("/v1/alerts"); }
  function alertRules() { return request("/v1/alerts/rules"); }
  function readyCheck() { return request("/v1/ready"); }
  /* 总览（旧 Overview：动态/名册/待审批/生产预检；汇总共用 dashboardSummary） */
  function dashboardActivity() { return request("/v1/dashboard/activity"); }
  function dashboardRoster() { return request("/v1/dashboard/roster"); }
  function pendingPolicyApprovals() { return request("/v1/policy/approvals/pending"); }
  function productionPreflight() { return request("/v1/production/preflight"); }
  /* 自改审查（旧 SelfModReview：提案列表/详情 + 后端确认链；
     批准类只透传后端门，小卡不触发） */
  function listSelfModProposals() { return request("/v1/selfmod/proposals"); }
  function getSelfModProposal(proposalId) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")));
  }
  function selfModConfirmTest(proposalId, body) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")) + "/confirm-test",
      { method: "POST", body: body || {} });
  }
  function selfModRunOnCopy(proposalId, body) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")) + "/run-on-copy",
      { method: "POST", body: body || {} });
  }
  function selfModConfirmPromote(proposalId, body) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")) + "/confirm-promote",
      { method: "POST", body: body || {} });
  }
  function selfModFinalize(proposalId, body) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")) + "/finalize",
      { method: "POST", body: body || {} });
  }
  function selfModRollback(proposalId, body) {
    return request("/v1/selfmod/proposals/" + enc(needId(proposalId, "提案 ID")) + "/rollback",
      { method: "POST", body: body || {} });
  }


  /* ===== pages35d 收尾补接：非路由件 =====
     E6Settings/VaultSection/TimezoneForm/GlobalSearch/HealthBar/
     DesktopDownloadLink。后端均为既有 /v1 路由（vault/a2a settings/
     workbench bots/sessions+files+memory search/system health），
     零后端改动、零 API 删除、旧入口保留。保险库完整凭据只经单条
     GET（getVaultEntry）按需取回，列表/导出后端只回掩码；锁/解锁/
     删除/生成密码只透传后端 owner 门，页面小卡只读查看不触发。
     E6 通知级别/免打扰/声音/日期格式/字体/快捷键/反馈本机记录
     无后端契约（旧页即 localStorage），不编造同步；版本走已有
     aboutInfo，反馈提交走已接 submitFeedback。DesktopDownloadLink
     无后端，纯外链常量，与旧组件写死地址一致。 */
  /* 保险库（旧 VaultSection：状态/锁/解锁/生成/强度/掩码导出/条目 CRUD） */
  function vaultStatus() { return request("/v1/vault/status"); }
  function vaultLock() {
    return request("/v1/vault/lock", { method: "POST", body: {} });
  }
  function vaultUnlock() {
    return request("/v1/vault/unlock", { method: "POST", body: {} });
  }
  function vaultGeneratePassword(length) {
    return request("/v1/vault/generate-password",
      { method: "POST", body: { length: Number(length) || 20 } });
  }
  function vaultPasswordStrength(password) {
    return request("/v1/vault/strength",
      { method: "POST", body: { password: needId(password, "密码") } });
  }
  function vaultExportMasked(spaceId) {
    return request("/v1/vault/export" + spaceQs(spaceId));
  }
  function listVaultEntries(opts) {
    opts = opts || {};
    var qs = qsOf([["type", opts.type], ["q", opts.q]]);
    if (opts.spaceId !== undefined && opts.spaceId !== null)
      qs += (qs ? "&" : "?") + "space_id=" + enc(opts.spaceId);
    return request("/v1/vault/entries" + qs);
  }
  function createVaultEntry(type, label, fields, ownership) {
    var body = putOwnership({ type: needId(type, "条目类型"),
      label: needId(label, "条目名称"), fields: fields || {} }, ownership);
    return request("/v1/vault/entries", { method: "POST", body: body });
  }
  function getVaultEntry(entryId, spaceId) {
    return request("/v1/vault/entries/" + enc(needId(entryId, "条目 ID")) + spaceQs(spaceId));
  }
  function updateVaultEntry(entryId, patch, spaceId) {
    return request("/v1/vault/entries/" + enc(needId(entryId, "条目 ID")) + spaceQs(spaceId),
      { method: "PATCH", body: patch || {} });
  }
  function deleteVaultEntry(entryId, spaceId) {
    return request("/v1/vault/entries/" + enc(needId(entryId, "条目 ID")) + spaceQs(spaceId),
      { method: "DELETE" });
  }
  /* 保险库接线：JSON 导入走后端加密存储（明文只在提交瞬间传输，
     后端只回掩码条目与逐条跳过原因）；Bot 使用条目只建 Hughes
     审批请求（保留边界 credential），绝不回明文。 */
  function importVaultEntries(entries, ownership) {
    var body = putOwnership(
      { entries: Array.isArray(entries) ? entries : [] }, ownership);
    return request("/v1/vault/import", { method: "POST", body: body });
  }
  function requestVaultEntryUse(entryId, agentId, purpose) {
    return request("/v1/vault/entries/" + enc(needId(entryId, "条目 ID")) + "/use-requests",
      { method: "POST", body: { agent_id: needId(agentId, "员工 ID"),
        purpose: purpose || "" } });
  }
  /* 时区与账号设置（旧 TimezoneForm：GET/PUT 同路，乐观锁 409 透传） */
  function accountSettings() { return request("/v1/a2a/settings"); }
  function updateAccountSettings(patch) {
    return request("/v1/a2a/settings", { method: "PUT", body: patch || {} });
  }
  function saveTimezone(timezone) {
    return updateAccountSettings({ timezone: needId(timezone, "时区") });
  }
  /* 全局搜索（旧 GlobalSearch 四源：员工/会话/文件/记忆；
     文件与记忆复用已有 searchFiles/searchMemory，页面注册表为本机） */
  function searchBots(query) {
    return request("/v1/workbench/bots?q=" + enc(needId(query, "搜索词")));
  }
  function searchSessions(query, limit) {
    return request("/v1/sessions/search?q=" + enc(needId(query, "搜索词")) +
      "&limit=" + (Number(limit) || 10));
  }
  function globalSearch(query, limit) {
    var q = needId(query, "搜索词");
    var n = Number(limit) || 10;
    var out = { query: q, bots: [], sessions: [], files: [], memory: [],
      errors: {} };
    function rows(d, keys) {
      for (var i = 0; i < keys.length; i++) {
        if (d && Array.isArray(d[keys[i]])) return d[keys[i]];
      }
      return [];
    }
    function job(key, promise, keys) {
      return promise.then(function (d) { out[key] = rows(d, keys); },
        function (e) { out.errors[key] = errorText(e); });
    }
    return Promise.all([
      job("bots", searchBots(q), ["bots"]),
      job("sessions", searchSessions(q, n), ["results", "items"]),
      job("files", searchFiles(q, n), ["results", "items", "files"]),
      job("memory", searchMemory(q, Math.min(n, 20)), ["results", "items"])
    ]).then(function () { return out; });
  }
  /* 主机健康条（旧 HealthBar：七字段，-1 哨兵映射为 null 绝不当真值） */
  function healthBar() {
    return systemHealth().then(function (d) {
      d = d || {};
      function num(v) {
        return (typeof v === "number" && isFinite(v) && v >= 0) ? v : null;
      }
      return { cpuPercent: num(d.cpu_percent),
        memoryPercent: num(d.memory_percent),
        diskUsedPercent: num(d.disk_used_percent),
        diskFreeGb: num(d.disk_free_gb),
        gatewayStatus: d.gateway_status || null,
        gatewayPort: num(d.gateway_port),
        uptimeSeconds: num(d.uptime_seconds) };
    });
  }
  /* pages35f 下载面:带鉴权 blob(ZIP/CSV),文件名取后端 Content-Disposition */
  function downloadMyDataZip() {
    return requestBlob("/v1/accounts/export/all",
      { method: "POST", body: { include_files: true } });
  }
  function downloadOpsLedger(format) {
    return requestBlob("/v1/ops/ledger/export?format=" + enc(format || "csv"));
  }
  /* pages35f 技能导入:multipart 文件(.zip/.md/.json),后端安全解包、默认未启用 */
  function importSkill(file) {
    if (!file) throw err("validation_error", "先选择技能文件");
    var fd = new FormData();
    fd.append("file", file);
    return request("/v1/skills/import", { method: "POST", body: fd, formData: true, timeoutMs: 60000 });
  }
  /* 插件启动状态（/v1/startup 的 plugins 真值，与桌面启动门同源）：
     只透传后端计数与脱敏失败明细；字段缺失如实报 unknown，不编造
     idle/done。接口仅本机回环可读，远端/中继读不到时由页面明示失败。 */
  function startupPlugins() {
    return request("/v1/startup").then(function (d) {
      var p = d && typeof d === "object" ? d.plugins : null;
      if (!p || typeof p !== "object") {
        return { status: "unknown", total: null, activated: null,
          failed: null, pending: null, failures: [],
          startedAt: null, finishedAt: null, missing: true };
      }
      function num(v) {
        return (typeof v === "number" && isFinite(v) && v >= 0) ? v : null;
      }
      var failures = Array.isArray(p.failures) ? p.failures.map(function (f) {
        f = f && typeof f === "object" ? f : {};
        return { pluginId: f.plugin_id == null ? null : String(f.plugin_id),
          error: f.error == null ? "" : String(f.error) };
      }) : [];
      return { status: typeof p.status === "string" && p.status ? p.status : "unknown",
        total: num(p.total), activated: num(p.activated),
        failed: num(p.failed), pending: num(p.pending),
        failures: failures,
        startedAt: p.started_at || null, finishedAt: p.finished_at || null,
        missing: false };
    });
  }
  /* 桌面版下载（旧 DesktopDownloadLink：无后端契约，纯外链常量） */
  function desktopDownloadLink() {
    return { label: "下载 Windows 桌面版",
      url: "https://github.com/yhd952700-prog/YHD/releases/latest" };
  }

  window.JarvisAdapter = {
    live: live,
    apiBase: apiBase,
    apiRejected: apiRejected,
    connected: function () { return !!token; },
    sessionInfo: function () { return sessionInfo; },
    jarvisBotId: function () { return jarvisBotId; },
    errorText: errorText,
    connect: connect,
    listEmployees: listEmployees,
    createEmployee: createEmployee,
    createBotDraft: createBotDraft,
    confirmBotDraft: confirmBotDraft,
    discardBotDraft: discardBotDraft,
    updateEmployee: updateEmployee,
    archiveEmployee: archiveEmployee,
    deleteEmployee: deleteEmployee,
    restoreEmployee: restoreEmployee,
    loadUsage: loadUsage,
    loadConnections: function(spaceId){return request("/v1/connection-center" + spaceQs(spaceId))},
    loadAuditEvents: function(limit){return request("/v1/audit/events?limit="+(limit||30)+"&reverse=true")},
    createMcpServer: function(body){return request("/v1/mcp/servers",{method:"POST",body:body})},
    listMcpServers: function(){return request("/v1/mcp/servers")},
    loadHistory: loadHistory,
    chatStream: chatStream,
    uploadFile: uploadFile,
    sessionIdFor: sessionIdFor,
    listSubscriptionPresets: listSubscriptionPresets,
    startOAuth: startOAuth,
    completeOAuth: completeOAuth,
    oidcDiscover: oidcDiscover,
    refreshOAuth: refreshOAuth,
    listProviders: listProviders,
    createProvider: createProvider,
    updateProviderKey: updateProviderKey,
    setProviderOwnership: setProviderOwnership,
    setProviderStatus: setProviderStatus,
    deleteProvider: deleteProvider,
    testConnection: testConnection,
    discoverModels: discoverModels,
    discoverPreview: discoverPreview,
    listModels: listModels,
    createModel: createModel,
    getGlobalDefault: getGlobalDefault,
    setGlobalDefault: setGlobalDefault,
    loadModelHub: loadModelHub,
    getModelBinding: getModelBinding,
    setModelBinding: setModelBinding,
    resolveModel: resolveModel,
    getPermission: getPermission,
    setPermission: setPermission,
    grantAll: grantAll,
    revokeAll: revokeAll,
    pauseAgent: pauseAgent,
    resumeAgent: resumeAgent,
    getApprovalPolicy: getApprovalPolicy,
    setApprovalPolicy: setApprovalPolicy,
    loadAgentAccess: loadAgentAccess,
    listApprovalRequests: listApprovalRequests,
    decideApprovalRequest: decideApprovalRequest,
    listSkillDrafts: listSkillDrafts, decideSkillDraft: decideSkillDraft,
    listSkillDraftApprovals: listSkillDraftApprovals,
    decideSkillDraftApproval: decideSkillDraftApproval,
    listCompanies: listCompanies,
    createCompany: createCompany,
    renameCompany: renameCompany,
    deleteCompany: deleteCompany,
    checkMemberEmail: checkMemberEmail,
    validateAllowedDomains: validateAllowedDomains,
    listTasks: listTasks,
    listChatSessions: listChatSessions,
    crossDeviceVersion: crossDeviceVersion,
    crossDeviceSnapshot: crossDeviceSnapshot,
    createPairingCode: createPairingCode,
    listPairedDevices: listPairedDevices,
    revokePairedDevice: revokePairedDevice,
    claimPairingCode: claimPairingCode,
    bindDeviceEmployee: bindDeviceEmployee,
    unbindDeviceEmployee: unbindDeviceEmployee,
    avatarSnapshot: avatarSnapshot,
    supplyMaterial: supplyMaterial,
    connectAvatarSSE: connectAvatarSSE,
    listBotTasks: listBotTasks,
    getTaskDetail: getTaskDetail,
    cancelTask: cancelTask,
    observeBot: observeBot,
    takeoverBot: takeoverBot,
    releaseBot: releaseBot,
    replayTask: replayTask,
    desktopStatus: desktopStatus,
    desktopSessionControl: desktopSessionControl,
    computerSummary: computerSummary,
    startDesktopSession: startDesktopSession,
    desktopScreenUrl: desktopScreenUrl,
    browserNavigate: browserNavigate,
    browserClose: browserClose,
    browserScreenUrl: browserScreenUrl,
    desktopScreenStreamPath: desktopScreenStreamPath,
    browserScreenStreamPath: browserScreenStreamPath,
    terminalState: terminalState,
    terminalStart: terminalStart,
    terminalCommand: terminalCommand,
    terminalClose: terminalClose,
    artifactDownloadUrl: artifactDownloadUrl,
    artifactText: artifactText,
    listRoutines: listRoutines, routinesSummary: routinesSummary,
    createRoutine: createRoutine, updateRoutine: updateRoutine,
    setRoutineEnabled: setRoutineEnabled, runRoutine: runRoutine,
    skipNextRoutine: skipNextRoutine, deleteRoutine: deleteRoutine,
    routineRuns: routineRuns, setRoutinesPauseAll: setRoutinesPauseAll,
    listReminders: listReminders, pendingReminders: pendingReminders,
    createReminder: createReminder, updateReminder: updateReminder,
    deleteReminder: deleteReminder,
    listInbox: listInbox, inboxSummary: inboxSummary, markInboxRead: markInboxRead,
    listNotifications: listNotifications, ackNotification: ackNotification,
    ackAllNotifications: ackAllNotifications, deleteNotification: deleteNotification,
    pushStatus: pushStatus, pushVapidKey: pushVapidKey,
    setPushEnabled: setPushEnabled,
    registerPushSubscription: registerPushSubscription,
    unregisterPushSubscription: unregisterPushSubscription,
    sendPushTest: sendPushTest,
    governanceStatus: governanceStatus, governancePause: governancePause,
    governanceResume: governanceResume,
    governanceEmergencyStop: governanceEmergencyStop,
    governanceEmergencyStopClear: governanceEmergencyStopClear,
    governanceClaims: governanceClaims, toolWhitelist: toolWhitelist,
    grantTool: grantTool, revokeTool: revokeTool,
    verificationChecklist: verificationChecklist,
    checkVerificationItem: checkVerificationItem,
    listSkills: listSkills, skillLibraryCatalog: skillLibraryCatalog,
    skillLibraryCategories: skillLibraryCategories,
    skillLibraryUsage: skillLibraryUsage,
    listSkillBindings: listSkillBindings, skillBindings: skillBindings,
    setSkillEnabled: setSkillEnabled, bindSkill: bindSkill,
    unbindSkill: unbindSkill, skillAudit: skillAudit, listPlugins: listPlugins,
    listMemoryEntries: listMemoryEntries, searchMemory: searchMemory,
    memoryLayers: memoryLayers, listMemoryDecisions: listMemoryDecisions,
    exportMemory: exportMemory, deleteMemoryEntry: deleteMemoryEntry,
    knowledgeStatus: knowledgeStatus,
    listKnowledgeDocuments: listKnowledgeDocuments,
    searchKnowledge: searchKnowledge,
    deleteKnowledgeDocument: deleteKnowledgeDocument,
    knowledgeEnterpriseStatus: knowledgeEnterpriseStatus,
    listEnterpriseDocuments: listEnterpriseDocuments,
    expiringEnterpriseDocuments: expiringEnterpriseDocuments,
    listFiles: listFiles, searchFiles: searchFiles, searchAllFiles: searchAllFiles,
    readFileContent: readFileContent, downloadFile: downloadFile,
    aboutInfo: aboutInfo, networkEgress: networkEgress,
    systemHealth: systemHealth, identitySummary: identitySummary,
    identityPrincipals: identityPrincipals, identityPermissions: identityPermissions,
    connectionDetail: connectionDetail, startConnectionOAuth: startConnectionOAuth,
    revokeConnection: revokeConnection,
    setConnectionOwnership: setConnectionOwnership,
    setConnectionVisibleBots: setConnectionVisibleBots,
    runTestField: runTestField, testFieldRuns: testFieldRuns,
    driveFiles: driveFiles,
    connectWordpress: connectWordpress, connectNotion: connectNotion,
    connectSlack: connectSlack,
    opsLayer0: opsLayer0, opsFleet: opsFleet, opsInbox: opsInbox,
    opsUnitCost: opsUnitCost, opsRouting: opsRouting,
    opsBalanceAlerts: opsBalanceAlerts, setOpsBalanceAlert: setOpsBalanceAlert,
    opsLedgerDrilldown: opsLedgerDrilldown, opsDailySummary: opsDailySummary,
    opsTokenWeekly: opsTokenWeekly, opsTokenRanking: opsTokenRanking,
    opsLockStatus: opsLockStatus, opsLock: opsLock, opsUnlock: opsUnlock,
    opsControl: opsControl, employeeBudget: employeeBudget,
    setEmployeeBudget: setEmployeeBudget,
    hostAllowlist: hostAllowlist, hostAllowlistVersions: hostAllowlistVersions,
    addHostAllowlist: addHostAllowlist, replaceHostAllowlist: replaceHostAllowlist,
    deleteHostAllowlist: deleteHostAllowlist,
    rollbackHostAllowlist: rollbackHostAllowlist,
    backupStatus: backupStatus, backupList: backupList,
    backupRunNow: backupRunNow, backupRestoreLatest: backupRestoreLatest,
    backupExportBundle: backupExportBundle,
    listSharedThreads: listSharedThreads, getSharedThread: getSharedThread,
    createSharedThread: createSharedThread,
    sendSharedThreadMessage: sendSharedThreadMessage,
    handoffSharedThread: handoffSharedThread,
    submitFeedback: submitFeedback, createSupportTicket: createSupportTicket,
    listSupportTickets: listSupportTickets, getSupportTicket: getSupportTicket,
    setSupportTicketStatus: setSupportTicketStatus,
    closeSupportTicket: closeSupportTicket,
    myDataExport: myDataExport, myUsagePolicy: myUsagePolicy,
    exportChat: exportChat, deleteMyDataPreview: deleteMyDataPreview,
    deleteMyDataConfirm: deleteMyDataConfirm,
    dashboardSummary: dashboardSummary, dashboardAnalytics: dashboardAnalytics,
    systemMetrics: systemMetrics, listAlerts: listAlerts,
    alertRules: alertRules, readyCheck: readyCheck,
    dashboardActivity: dashboardActivity, dashboardRoster: dashboardRoster,
    pendingPolicyApprovals: pendingPolicyApprovals,
    productionPreflight: productionPreflight,
    listSelfModProposals: listSelfModProposals,
    getSelfModProposal: getSelfModProposal,
    selfModConfirmTest: selfModConfirmTest, selfModRunOnCopy: selfModRunOnCopy,
    selfModConfirmPromote: selfModConfirmPromote,
    selfModFinalize: selfModFinalize, selfModRollback: selfModRollback,
    vaultStatus: vaultStatus, vaultLock: vaultLock,
    vaultUnlock: vaultUnlock, vaultGeneratePassword: vaultGeneratePassword,
    vaultPasswordStrength: vaultPasswordStrength,
    vaultExportMasked: vaultExportMasked, listVaultEntries: listVaultEntries,
    createVaultEntry: createVaultEntry, getVaultEntry: getVaultEntry,
    importVaultEntries: importVaultEntries,
    requestVaultEntryUse: requestVaultEntryUse,
    updateVaultEntry: updateVaultEntry, deleteVaultEntry: deleteVaultEntry,
    accountSettings: accountSettings,
    updateAccountSettings: updateAccountSettings, saveTimezone: saveTimezone,
    searchBots: searchBots, searchSessions: searchSessions,
    globalSearch: globalSearch, healthBar: healthBar,
    downloadMyDataZip: downloadMyDataZip, downloadOpsLedger: downloadOpsLedger,
    importSkill: importSkill,
    startupPlugins: startupPlugins,
    desktopDownloadLink: desktopDownloadLink
  };
})();
