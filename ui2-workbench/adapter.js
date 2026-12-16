/* JARVIS 2.0 第1步前端适配层（单接缝）：
   页面代码（index.html）零 fetch、零后端路径字符串；全部网络请求、
   路径拼接、后端字段映射只在本文件。页面只调用 window.JarvisAdapter。
   模式：URL 带 ?live=1 才接真实后端；无参数 = 原型模式，本文件不发任何请求。
   可选 ?api=http://127.0.0.1:端口 指定后端源（默认同源），供联调。
   凭证：local-session 令牌只存本文件闭包内存变量，永不写
   localStorage/sessionStorage/DOM/日志；刷新页面重新换取。
   失败一律抛 {code,message,status} 诚实错误，绝不编造回复或假成功。 */
(function () {
  "use strict";
  var qs = new URLSearchParams(location.search);
  var live = qs.get("live") === "1" || qs.get("live") === "true";
  var apiBase = (qs.get("api") || "").replace(/\/+$/, "");

  var token = null;          /* 凭证：仅内存 */
  var sessionInfo = null;    /* principal / model_configured 等非凭证信息 */
  var jarvisBotId = null;    /* 后端预建贾维斯 Bot 的不可变 ID（prebuilt） */

  function err(code, message, status) {
    var e = new Error(message);
    e.code = code; e.status = status || 0;
    return e;
  }
  function errorText(e) {
    if (!e) return "未知错误";
    return (e.message || String(e)) + (e.code ? "（" + e.code + "）" : "");
  }

  /* 后端错误信封：detail 可为 {code,message} / 字符串 / 数组（422 校验） */
  function parseError(status, bodyText) {
    var code = "http_" + status, message = "后端返回 HTTP " + status;
    try {
      var body = JSON.parse(bodyText);
      var d = body && body.detail;
      if (d && typeof d === "object" && !Array.isArray(d)) {
        if (d.code) code = String(d.code);
        if (d.message) message = String(d.message);
      } else if (typeof d === "string" && d) {
        message = d;
      } else if (Array.isArray(d) && d.length) {
        code = "validation_error";
        message = d.map(function (x) { return (x && x.msg) || ""; }).filter(Boolean).join("；") || message;
      } else if (body && body.message) {
        message = String(body.message);
      }
    } catch (ignore) { /* 非 JSON 错误体：保留 HTTP 状态文案 */ }
    return err(code, message, status);
  }

  function rawFetch(path, opts, timeoutMs) {
    opts = opts || {};
    var headers = { "Accept": "application/json" };
    if (opts.body !== undefined) headers["Content-Type"] = "application/json";
    if (token && !opts.noAuth) headers["Authorization"] = "Bearer " + token;
    var ctl = null, timer = null;
    if (timeoutMs && typeof AbortController !== "undefined") {
      ctl = new AbortController();
      timer = setTimeout(function () { ctl.abort(); }, timeoutMs);
    }
    return fetch(apiBase + path, {
      method: opts.method || "GET",
      headers: headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: ctl ? ctl.signal : undefined,
      credentials: "same-origin"
    }).then(function (resp) {
      if (timer) clearTimeout(timer);
      return resp;
    }, function (e) {
      if (timer) clearTimeout(timer);
      if (e && e.name === "AbortError") throw err("timeout", "请求后端超时（" + Math.round(timeoutMs / 1000) + " 秒无响应）");
      throw err("network_unreachable", "连不上后端（" + (apiBase || location.origin) + "）：" + ((e && e.message) || e));
    });
  }

  /* ① 本地会话：回环静默换令牌（无账号/注册/登录屏）。
     非回环来源后端返回 403 LOCAL_SESSION_LOCAL_ONLY，诚实上抛。 */
  function connect() {
    return rawFetch("/v1/auth/local-session", { method: "POST", body: { client: "web" }, noAuth: true }, 15000)
      .then(function (resp) {
        return resp.text().then(function (text) {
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

  /* 带鉴权 JSON 请求；令牌过期（401）时重新换本地会话并重试一次。 */
  function request(path, opts) {
    opts = opts || {};
    function once() {
      return rawFetch(path, opts, opts.timeoutMs || 15000).then(function (resp) {
        return resp.text().then(function (text) {
          if (!resp.ok) throw parseError(resp.status, text);
          if (!text) return {};
          try { return JSON.parse(text); }
          catch (e) { throw err("bad_response", "后端响应不是合法 JSON（" + path + "）"); }
        });
      });
    }
    if (!token) return connect().then(once);
    return once().catch(function (e) {
      if (e && e.status === 401) { token = null; return connect().then(once); }
      throw e;
    });
  }

  /* ---- 字段映射（后端 DTO ⇄ 页面员工形状，只在本文件改名） ---- */
  var AVATAR_ID_RE = /^jarvis-family-(0[1-9]|1[0-4])$/;
  function mapBot(bot) {
    if (!bot || !bot.id) return null;
    var avatarId = (typeof bot.avatar_id === "string" && AVATAR_ID_RE.test(bot.avatar_id)) ? bot.avatar_id : null;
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
      avatar_id: avatarId,               /* 缺失/非法 → null，页面显示中性占位，不随机冒充 */
      custom_avatar: null,               /* 自定义头像文件面需带鉴权读取，本步未接，不假装 */
      parentAgentId: bot.parent_agent_id ? String(bot.parent_agent_id) : "jarvis",
      model: bot.model_id ? String(bot.model_id) : "继承全局默认",
      backupModel: bot.fallback_model_id ? String(bot.fallback_model_id) : "继承全局默认",
      /* Memory Scope / Provider ID：后端未回字段时留空，页面诚实显示「后端未提供」，不冒充默认值 */
      memoryScope: ["private", "department", "global"].indexOf(bot.memory_scope) >= 0 ? bot.memory_scope : "",
      providerId: bot.provider_id ? String(bot.provider_id) : "",
      skills: Array.isArray(bot.tools) && bot.tools.length ? bot.tools.join("、") : "未设置（后端未提供）",
      toolPerm: "后端未提供（待权限中心接入）",
      permProfile: "后端未提供（待权限中心接入）",
      approval: "后端未提供（待权限中心接入）",
      perm: "后端未提供（待权限中心接入）",
      paused: paused,
      status: status,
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

  /* ② 员工列表：GET /v1/workbench/bots → {bots,count}
     预建贾维斯 Bot（prebuilt）不是员工：单独记 ID 供聊天会话用，不进列表。 */
  function listEmployees() {
    return request("/v1/workbench/bots").then(function (data) {
      var bots = (data && Array.isArray(data.bots)) ? data.bots : [];
      var employees = [];
      bots.forEach(function (bot) {
        var e = mapBot(bot);
        if (!e) return;
        if (e.prebuilt) { jarvisBotId = e.id; return; }
        employees.push(e);
      });
      return { employees: employees, jarvisBotId: jarvisBotId, count: employees.length };
    });
  }

  /* ③ 创建员工：POST /v1/workbench/bots 真落库，返回后端行映射。
     avatar_id/parent_agent_id/department/fallback_model_id/memory_scope/
     provider_id 为 Registry 增量字段：后端列落地前会被忽略（不报错），
     落地后同请求直接持久化。memory_scope 枚举 private/department/global；
     provider_id 为独立不可变 ID，可空（空 → null，不指定供应商）。 */
  function createEmployee(form) {
    var scope = ["private", "department", "global"].indexOf(form.memoryScope) >= 0 ? form.memoryScope : "private";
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
      provider_id: providerId || null
    };
    return request("/v1/workbench/bots", { method: "POST", body: body }).then(function (data) {
      var e = mapBot(data && data.bot);
      if (!e) throw err("bad_response", "后端创建响应缺少员工记录");
      return e;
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
      client_request_id: opts.clientRequestId || undefined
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
              if (buf.trim()) handleFrame(buf);
              if (!done) throw err("stream_truncated", "回复流中断，未收到完成帧（内容可能不完整）");
              return done;
            }
            buf += decoder.decode(r.value, { stream: true });
            var idx;
            while ((idx = buf.indexOf("\n\n")) >= 0) {
              handleFrame(buf.slice(0, idx));
              buf = buf.slice(idx + 2);
            }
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

  window.JarvisAdapter = {
    live: live,
    apiBase: apiBase,
    connected: function () { return !!token; },
    sessionInfo: function () { return sessionInfo; },
    jarvisBotId: function () { return jarvisBotId; },
    errorText: errorText,
    connect: connect,
    listEmployees: listEmployees,
    createEmployee: createEmployee,
    loadHistory: loadHistory,
    chatStream: chatStream,
    sessionIdFor: sessionIdFor
  };
})();
