/* JarvisClean.hermes — Hermes Agent 前端成熟逻辑移植（2026-12-19）
   来源：NousResearch/hermes-agent HEAD f475d8c，现行 apps/desktop +
   apps/shared（web/ 为已弃用 Dashboard，不作标准、未取材）。
   许可证：MIT License, Copyright (c) 2025 Nous Research（全文见
   仓库 NOTICE.md「Hermes Agent」节）。TS 类型剥除、其余逻辑逐字
   移植的函数：searchFold/fuzzyScore/fuzzyScoreMulti/fuzzyRank
   (apps/shared/src/fuzzy.ts)、reconnectBackoffDelayMs/isStableOpen
   (apps/shared/src/reconnect-backoff.ts)、tableCells/inlineCode
   (apps/desktop/src/lib/markdown-section.ts)、sanitizeLanguageTag
   (apps/desktop/src/lib/markdown-code.ts)。
   形态移植（React 组件不硬塞单文件）：IME Enter 守卫模式
   (apps/desktop composer enter-stale-ime-flag 回归 #44135)、
   markdown 安全子集渲染（Hermes 本体为 React+Streamdown 组件层，
   待组件层分批；此处只用其纯函数 + 转义优先子集，绝不放行原始
   HTML）。本文件为源，构建时逐字内联进 index.html（foundation
   之后），build-candidate.py 校验内联副本防漂移。 */
(function () {
  "use strict";
  if (!window.JarvisClean || !JarvisClean.register) return;

  /* ---- fuzzy（apps/shared/src/fuzzy.ts） ---- */
  var WORD_BOUNDARY = /[-_\/.\s]/;
  function searchFold(value) {
    return String(value).toLowerCase().replace(/[-_.]/g, " ");
  }
  function isBoundary(target, index) {
    if (index === 0) return true;
    var prev = target[index - 1];
    if (WORD_BOUNDARY.test(prev)) return true;
    var cur = target[index];
    return prev === prev.toLowerCase() && cur !== cur.toLowerCase() && cur === cur.toUpperCase();
  }
  function fuzzyScore(target, query) {
    if (!query) return { score: 0, positions: [] };
    target = String(target);
    var lowerTarget = searchFold(target);
    var lowerQuery = searchFold(query);
    var positions = [], score = 0, prevIndex = -1, searchFrom = 0;
    for (var qi = 0; qi < lowerQuery.length; qi++) {
      var idx = lowerTarget.indexOf(lowerQuery[qi], searchFrom);
      if (idx < 0) return null;
      positions.push(idx);
      score += 1;
      if (prevIndex >= 0 && idx === prevIndex + 1) score += 5;
      else if (prevIndex >= 0) score -= Math.min(idx - prevIndex - 1, 3);
      if (isBoundary(target, idx)) score += 3;
      if (idx === 0) score += 5;
      prevIndex = idx;
      searchFrom = idx + 1;
    }
    if (positions.length && positions[0] === 0 &&
        positions[positions.length - 1] === positions.length - 1) score += 8;
    if (lowerTarget === lowerQuery) score += 20;
    score -= lowerTarget.length * 0.01;
    return { score: score, positions: positions };
  }
  function fuzzyScoreMulti(target, query) {
    var tokens = String(query).trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!tokens.length) return { score: 0, positions: [] };
    var score = 0, seen = {}, positions = [];
    for (var i = 0; i < tokens.length; i++) {
      var match = fuzzyScore(target, tokens[i]);
      if (!match) return null;
      score += match.score;
      match.positions.forEach(function (pos) {
        if (!seen[pos]) { seen[pos] = 1; positions.push(pos); }
      });
    }
    positions.sort(function (a, b) { return a - b; });
    return { score: score, positions: positions };
  }
  function fuzzyRank(items, query, toText) {
    var trimmed = String(query || "").trim();
    if (!trimmed) return items.map(function (item) {
      return { item: item, score: 0, positions: [] };
    });
    var ranked = [];
    items.forEach(function (item, index) {
      var match = fuzzyScoreMulti(toText(item), trimmed);
      if (match) ranked.push({ item: item, score: match.score,
        positions: match.positions, index: index });
    });
    ranked.sort(function (a, b) { return b.score - a.score || a.index - b.index; });
    return ranked.map(function (r) {
      return { item: r.item, score: r.score, positions: r.positions };
    });
  }

  /* ---- reconnect backoff（apps/shared/src/reconnect-backoff.ts） ---- */
  var DEFAULT_BASE_DELAY_MS = 300;
  var RECONNECT_STABLE_OPEN_MS = 5000;
  var DEFAULT_CAP_MS = 15000;
  var MAX_EXPONENT = 32;
  function isStableOpen(openedAt, now) {
    if (now == null) now = Date.now();
    return openedAt !== null && openedAt !== undefined &&
      now - openedAt >= RECONNECT_STABLE_OPEN_MS;
  }
  function reconnectBackoffDelayMs(attempt, options) {
    options = options || {};
    var baseDelayMs = options.baseDelayMs != null ? options.baseDelayMs : DEFAULT_BASE_DELAY_MS;
    var capMs = options.capMs != null ? options.capMs : DEFAULT_CAP_MS;
    var exponent = Math.min(Math.max(0, Math.trunc(attempt)), MAX_EXPONENT);
    var ceiling = Math.min(capMs, baseDelayMs * Math.pow(2, exponent));
    return options.jitter === false ? ceiling : Math.random() * ceiling;
  }

  /* ---- markdown 纯函数（markdown-section.ts / markdown-code.ts） ---- */
  function tableCells(line) {
    var inner = String(line).trim().replace(/^\|/, "").replace(/\|$/, "");
    return inner.split(/(?<!\\)\|/).map(function (cell) {
      return cell.trim().replace(/\\\|/g, "|");
    });
  }
  function inlineCode(text) {
    return String(text).split(/(`[^`]+`)/).filter(Boolean).map(function (part) {
      return part.startsWith("`") && part.endsWith("`")
        ? { code: true, text: part.slice(1, -1) }
        : { code: false, text: part };
    });
  }
  var VALID_LANGUAGE_RE = /^[a-z0-9][a-z0-9+#-]*$/i;
  function sanitizeLanguageTag(tag) {
    var first = String(tag || "").trim().split(/\s/, 1)[0] || "";
    return VALID_LANGUAGE_RE.test(first) && first.length <= 16 ? first.toLowerCase() : "";
  }

  /* ---- markdown 安全子集渲染（转义优先，原始 HTML 永不放行） ---- */
  function escHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;",
               '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function inlineHTML(text) {
    return inlineCode(text).map(function (span) {
      if (span.code) return "<code>" + escHtml(span.text) + "</code>";
      var h = escHtml(span.text);
      h = h.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+|mailto:[^\s)]+)\)/g,
        function (m, label, url) {
          if (/&quot;|&#39;/.test(url)) return m;
          return '<a href="' + url + '" target="_blank" rel="noopener noreferrer">' + label + "</a>";
        });
      h = h.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      h = h.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
      h = h.replace(/~~([^~]+)~~/g, "<del>$1</del>");
      return h;
    }).join("");
  }
  function isDelimiterRow(cells) {
    return cells.length > 0 && cells.every(function (c) { return /^:?-{3,}:?$/.test(c); });
  }
  function mdHTML(text) {
    var lines = String(text == null ? "" : text).replace(/\r\n?/g, "\n").split("\n");
    var out = [], para = [], list = null, quote = [];
    function flushPara() {
      if (para.length) { out.push("<p>" + para.map(inlineHTML).join("<br>") + "</p>"); para = []; }
    }
    function flushList() {
      if (list) {
        out.push("<" + list.tag + ">" + list.items.map(function (it) {
          return "<li>" + inlineHTML(it) + "</li>";
        }).join("") + "</" + list.tag + ">");
        list = null;
      }
    }
    function flushQuote() {
      if (quote.length) {
        out.push("<blockquote>" + quote.map(inlineHTML).join("<br>") + "</blockquote>");
        quote = [];
      }
    }
    function flushAll() { flushPara(); flushList(); flushQuote(); }
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      var fence = line.match(/^\s*(`{3,}|~{3,})\s*([^\s`~]*)\s*$/);
      if (fence) {
        flushAll();
        var lang = sanitizeLanguageTag(fence[2]);
        var body = [];
        i++;
        while (i < lines.length && !/^\s*(`{3,}|~{3,})\s*$/.test(lines[i])) {
          body.push(lines[i]); i++;
        }
        out.push('<pre class="md-code"' + (lang ? ' data-lang="' + lang + '"' : "") +
          "><code>" + escHtml(body.join("\n")) + "</code></pre>");
        continue;
      }
      if (!line.trim()) { flushAll(); continue; }
      if (/^\s*\|/.test(line) && i + 1 < lines.length &&
          isDelimiterRow(tableCells(lines[i + 1]))) {
        flushAll();
        var head = tableCells(line);
        var rows = [];
        i += 2;
        while (i < lines.length && /^\s*\|/.test(lines[i])) {
          rows.push(tableCells(lines[i])); i++;
        }
        i--;
        out.push('<div class="md-tablewrap"><table class="md-table"><thead><tr>' +
          head.map(function (c) { return "<th>" + inlineHTML(c) + "</th>"; }).join("") +
          "</tr></thead><tbody>" + rows.map(function (r) {
            return "<tr>" + head.map(function (_, ci) {
              return "<td>" + inlineHTML(r[ci] || "") + "</td>";
            }).join("") + "</tr>";
          }).join("") + "</tbody></table></div>");
        continue;
      }
      var heading = line.match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
      if (heading) {
        flushAll();
        var lvl = Math.min(6, heading[1].length + 2);
        out.push("<h" + lvl + ' class="md-h">' + inlineHTML(heading[2]) + "</h" + lvl + ">");
        continue;
      }
      if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
        flushAll(); out.push('<hr class="md-hr">'); continue;
      }
      var ul = line.match(/^\s*[-*+]\s+(.*)$/);
      var ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
      if (ul || ol) {
        flushPara(); flushQuote();
        var tag = ul ? "ul" : "ol";
        if (!list || list.tag !== tag) { flushList(); list = { tag: tag, items: [] }; }
        list.items.push((ul || ol)[1]);
        continue;
      }
      var bq = line.match(/^\s*>\s?(.*)$/);
      if (bq) { flushPara(); flushList(); quote.push(bq[1]); continue; }
      flushList(); flushQuote();
      para.push(line.trim());
    }
    flushAll();
    return out.join("");
  }

  /* 列表预览纯文本：剥 markdown 标记（标题/粗斜/代码/链接/列表），
     预览不露 ## ** 原始符号。 */
  function mdPlain(text) {
    return String(text == null ? "" : text)
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/^#{1,6}\s+/gm, "")
      .replace(/^\s*[-*+]\s+/gm, "")
      .replace(/^\s*>\s?/gm, "")
      .replace(/[*_`~]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  /* ---- IME Enter 守卫（composer #44135 形态移植） ----
     组字中 Enter 只确认预编辑、绝不发送；compositionend 丢失时
     composing 标志会卡死——keydown 的 isComposing 为真值源自愈，
     blur 亦清标志（组字不跨失焦存活）。 */
  function imeEnter(el, onEnter) {
    if (!el || el.__jcImeEnter) return;
    el.__jcImeEnter = true;
    var composing = false;
    el.addEventListener("compositionstart", function () { composing = true; });
    el.addEventListener("compositionend", function () { composing = false; });
    el.addEventListener("blur", function () { composing = false; });
    el.addEventListener("keydown", function (e) {
      if (composing && !e.isComposing) composing = false;
      if (composing || e.isComposing || e.keyCode === 229) return;
      if (e.key === "Enter" && !e.shiftKey) onEnter(e);
    });
  }

  JarvisClean.register("hermes", {
    searchFold: searchFold,
    fuzzyScore: fuzzyScore,
    fuzzyScoreMulti: fuzzyScoreMulti,
    fuzzyRank: fuzzyRank,
    reconnectBackoffDelayMs: reconnectBackoffDelayMs,
    isStableOpen: isStableOpen,
    RECONNECT_STABLE_OPEN_MS: RECONNECT_STABLE_OPEN_MS,
    tableCells: tableCells,
    inlineCode: inlineCode,
    sanitizeLanguageTag: sanitizeLanguageTag,
    mdHTML: mdHTML,
    mdPlain: mdPlain,
    imeEnter: imeEnter
  });
})();
