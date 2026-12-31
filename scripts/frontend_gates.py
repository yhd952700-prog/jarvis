#!/usr/bin/env python3
"""JARVIS 工作台前端常驻门唯一权威（fe-suggest-d 分片A，2026-12-19）。

两道门，fail-closed，超限/缺失/未登记一律非零退出：
1. 性能预算门 `budget`：首屏体积（raw+gzip）、islands bundle、作者源、
   内嵌图片（总量/单张/张数）、字体（@font-face/外链字体，系统字体栈）、
   外链脚本样式、PWA 图标、entry 静态 import 上限（新 island 超限须改
   动态 import 懒加载分片）、懒加载分片（出货 ui2-clean/assets/*.js 单片
   与总量）、非懒加载 <img> 上限。预算唯一来源
   frontend/gates/perf-budget.json，调预算须同提交登记原因。
2. 视觉回归常驻门 `visual`：Playwright（仓内唯一浏览器栈，deploy-closure
   extra 声明）桌面 1440x900 / 手机 390x844 同场景截图，与
   frontend/gates/visual-baseline/ 基线逐像素对比（Pillow，口径承
   docs/visual-baseline-20261219.md §7：通道差 >8 计变化，单张变化占比
   >0.1% FAIL；缺失/多余/尺寸不一致 FAIL）。基线文件 sha256 必须与
   manifest.json 登记一致——未登记的基线改动直接 FAIL。更新基线只能
   `visual --update-baseline --reason <原因>`，自动追加 REGISTER.md 登记
   （日期/原因/HEAD/文件哈希），无 reason 拒绝执行。

旧散落检查 docs/visual-baseline-diff.py 已并入本文件并删除，不留第二套
像素对比。用法：
  python3 scripts/frontend_gates.py budget
  python3 scripts/frontend_gates.py visual [--shots-dir DIR]
  python3 scripts/frontend_gates.py visual --update-baseline --reason "..."
  python3 scripts/frontend_gates.py self-test
浏览器二进制：默认 Playwright 自带 chromium；$JARVIS_BROWSER_BINARY 可指定。
"""
import argparse
import base64
import datetime
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote_to_bytes
from html import unescape as _html_unescape

ROOT = Path(__file__).resolve().parents[1]
BUDGET_PATH = ROOT / "frontend/gates/perf-budget.json"
BASELINE_DIR = ROOT / "frontend/gates/visual-baseline"
MANIFEST_PATH = BASELINE_DIR / "manifest.json"
REGISTER_PATH = BASELINE_DIR / "REGISTER.md"
INDEX_HTML = ROOT / "ui2-clean/index.html"
ENTRY_TS = ROOT / "frontend/src/workbench/entry.ts"
ISLANDS_START = "/*__JARVIS_ISLANDS_START__*/"
ISLANDS_END = "/*__JARVIS_ISLANDS_END__*/"
# fix24: numeric/named entities without the semicolon still
# decode in attribute values (&#58//, &colon//), so ; is optional.
_SLASH = (r"(?:/|\\|&#0*47(?!\d);?|&#x0*2f(?![0-9a-f]);?"
          r"|&sol;?|&bsol;?)")
# Browsers strip ASCII tab/CR/LF anywhere in a URL, so a scheme
# split by them (ht<TAB>tps://, ht&#9;tps:// after entity decode)
# still loads external (fix22).
# http/https are special schemes: the URL parser makes the
# slashes optional, so https:cdn.example/x and https:/cdn.example/x
# load off-origin exactly like https://cdn.example/x (cluster29).
# Protocol-relative still needs both slashes.
# cluster40: ws/wss are external loads in the same counted
# contexts (turbo-stream-source src, link/img/setAttribute
# spellings measured 0); only the WebSocket constructor
# pattern knew the scheme. Navigation stays uncounted
# because <a href> is in no counted pattern.
_EXT_URL = (rf"(?:h[\t\r\n]*t[\t\r\n]*t[\t\r\n]*p[\t\r\n]*s?"
            rf"|w[\t\r\n]*s[\t\r\n]*s?"
            rf"[\t\r\n]*(?::|&#0*58(?!\d);?|&#x0*3a(?![0-9a-f]);?"
            rf"|&colon;?)"
            rf"(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])"
            rf"|{_SLASH}{_SLASH})")
# Comments between callee and paren (fetch /*x*/ ("https://..."))
# are still the same call (fix22); multiple block comments and a
# line comment (fetch /*a*/ /*b*/ (...), fetch //x\n(...)) read 0
# when only one block comment was allowed (fix24).
_CALL_GAP = r"(?:\s|/\*[^*]*\*/|//[^\n]*\n)*"
# CSS has no line comments; url(/*c*/"https://...") is one load.
_CSS_GAP = r"(?:\s|/\*[^*]*\*/)*"
# A quoted ">" in an earlier attribute (<img alt="a>b" src=...>)
# does not end the tag; [^>]* stopped there and the load
# attribute after it measured 0 (cluster29).
_TAG_GAP = r"(?:[^>'\"]|\"[^\"]*\"|'[^']*')*"


def _external_load_count(text: str) -> int:
    """Count external resource loads in shipped HTML/CSS/JS text.

    Only <script>/<link> src/href and @import were counted: an
    external <img>/<iframe>/<video>/<source>/<embed>, <object data>,
    video poster, srcset candidate, dynamic import("https://...") /
    importScripts("//...") (cluster23: fix20 missed importScripts),
    new Worker("//...") or CSS url(https://.../bg.png) all measured
    0 against the 0 budget (fix20). Font url()s stay in the font
    counter, not double-counted here. <a href> is navigation, not a
    load, and stays uncounted.
    """
    # <base href="//cdn/"> repoints every relative load off-origin
    # while each src still reads local; <frame>/<image>/<use>/
    # <feImage> href, link imagesrcset, and the network APIs
    # (fetch/XHR/WebSocket/EventSource/sendBeacon) likewise loaded
    # external resources at a measured 0 against the 0 budget
    # (cluster24). Same-origin API calls stay uncounted: only
    # absolute/protocol-relative URLs match.
    # Entity-encoded tab/CR/LF in a scheme decode then strip like
    # the literal forms (fix22).
    text = re.sub(
        r"&#0*(?:9|10|13)(?!\d);?|&#x0*[9ad](?![0-9a-f]);?"
        r"|&(?:tab|newline);?", "", text, flags=re.I)
    # Entity-encoded scheme letters (&#104;ttps://) decode in
    # attribute values before URL parsing, so they load external
    # while the literal scheme pattern reads 0 (cluster27).
    def _entity_letter(m):
        code = int(m.group(1), 10) if m.group(1) else int(m.group(2), 16)
        return chr(code) if code < 128 and chr(code).isalpha() else m.group(0)
    text = re.sub(r"&#(\d+);?|&#x([0-9a-f]+);?", _entity_letter,
                  text, flags=re.I)
    # fix23: &#32;https:// entity-decodes to a leading space the
    # URL parser strips, so it loads external too.
    text = re.sub(r"&#0*32(?!\d);?|&#x0*20(?![0-9a-f]);?", " ",
                  text, flags=re.I)
    # JS string escapes decode before the URL is fetched, so
    # fetch("\u0068ttps://...") / "https\u003a//..." load
    # external while the literal scheme reads 0 (cluster29).
    def _js_escape(m):
        code = int(m.group(1) or m.group(2) or m.group(3), 16)
        ch = chr(code) if code < 128 else ""
        return ch if ch.isalpha() or ch in ":/\\" else m.group(0)
    # \u{68}ttps is the same escape with braces; CSS escapes
    # (\68 ttps, https\3a//) decode in stylesheets likewise --
    # both read 0 (fix24). CSS decoding is limited to the
    # scheme letters h/t/p/s and :/ code points.
    text = re.sub(
        r"\\u([0-9a-f]{4})|\\x([0-9a-f]{2})|\\u\{([0-9a-f]+)\}",
        _js_escape, text, flags=re.I)
    text = re.sub(r"\\(68|74|70|73|48|54|50|53|3a|2f)[ \t]?",
                  lambda m: chr(int(m.group(1), 16)), text, flags=re.I)
    # A literal split across concatenated strings loads the
    # joined URL: fetch("https:" + "//cdn/x") and
    # el.src = "https://" + "cdn.example/x" measured 0
    # (cluster30). Joining quote-plus-quote only merges the
    # two literal spellings; variable parts stay uncounted.
    text = re.sub(r"(['\"`])\s*\+\s*(['\"`])", "", text)
    # The URL parser strips leading C0 controls/spaces, so
    # src="&#1;https://..." (entity-decoded) loads external
    # while the scheme pattern reads 0 (cluster29).
    text = re.sub(
        r"(['\"`=]\s*)(?:&#0*(?:[1-9]|[12]\d|3[0-2]);"
        r"|&#x0*(?:[1-9a-f]|[12][0-9a-f]|3[0-2]);|[\x00-\x20])+",
        r"\1", text, flags=re.I)
    # fix25: an escaped slash in a JS/JSON string
    # ("https:\\/\\/cdn.example/") decodes to https:// before
    # the URL is fetched, but the literal scheme pattern read 0.
    text = text.replace("\\/", "/")
    # fix27: optional chaining loads like the dotted forms --
    # fetch?.(...), serviceWorker?.register(...),
    # window?.["fetch"](...), el.setAttribute?.('src', ...) all
    # measured 0 against the 0 budget. Normalising ?. to the
    # dotted spelling only merges the two literal forms.
    text = (text.replace("?.(", "(").replace("?.[", "[")
            .replace("?.", "."))
    # fix28: a backtick literal name loads like the quoted form
    # (el[`src`] = ..., window[`fetch`](...),
    # setAttribute(`src`, ...)) but bracket/call patterns only
    # allowed quotes. Normalising an identifier-only template
    # literal to the quoted spelling merges the two forms; a
    # template carrying a URL or interpolation is untouched.
    text = re.sub(r"`([A-Za-z][\w-]*)`", r"'\1'", text)
    # fix28: 'https://'.concat('cdn/x') joins like the
    # quote-plus-quote form above and read 0.
    text = re.sub(r"(['\"`])\s*\.concat\s*\(\s*(['\"`])", "", text)
    # fix28: a scheme-only literal completed at runtime --
    # fetch(`https://${host}/x`), fetch('https://' + host),
    # el.src = 'https://'.concat(host) -- loads off-origin
    # but the host lookahead read 0. Padding the scheme with
    # a placeholder host lets the load-context patterns below
    # count it; a bare scheme string built for display (the
    # shipped linkifier's `http://${e}`) has no load context
    # and stays uncounted.
    text = re.sub(
        r"(['\"`])(https?|wss?)://(?=\1\s*(?:\+|\.concat\s*\())",
        r"\1\2://x", text, flags=re.I)
    text = re.sub(r"`(https?|wss?)://(?=\$\{)", r"`\1://x",
                  text, flags=re.I)
    # fix29: a scheme-only literal with the slashes also left
    # to runtime -- fetch('https:' + host), fetch(`https:${host}`),
    # new WebSocket('wss:' + host) -- loads off-origin (special
    # schemes make the slashes optional) but the padding above
    # required :// and read 0.
    text = re.sub(
        r"(['\"`])(https?|wss?):/{0,2}(?=\1\s*(?:\+|\.concat\s*\())",
        r"\1\2://x", text, flags=re.I)
    text = re.sub(r"`(https?|wss?):/{0,2}(?=\$\{)", r"`\1://x",
                  text, flags=re.I)
    # fix29: CSS identifier escapes spell the same function/at-rule
    # -- u\\72l(https://...), \\75rl(...), @\\69mport 'https://...'
    # load while the literal url(/@import patterns read 0. Only the
    # url/@import spellings are normalised; other identifiers keep
    # their spelling.
    def _css_word(word):
        return "".join(
            rf"(?:{ch}|\\0*{ord(ch):x}\s?)" for ch in word)
    text = re.sub(_css_word("url") + r"\s*\(", "url(", text,
                  flags=re.I)
    text = re.sub("@" + _css_word("import") + r"\b", "@import",
                  text, flags=re.I)
    # fix29: JS octal string escapes decode before the URL is
    # fetched -- fetch('\\150ttps://...') and
    # fetch('https\\72//...') load external while the literal
    # scheme reads 0. Only the scheme-letter/colon/slash octal
    # spellings are decoded, after the CSS url/@import forms
    # above so u\\72l( is not read as an octal colon.
    text = re.sub(
        r"\\(150|164|160|163|72|57)(?![0-7])",
        lambda m: chr(int(m.group(1), 8)), text)
    # fix29: String.raw`https://...` is the same literal URL with
    # a tag in front; fetch(String.raw`...`), img.src =
    # String.raw`...` and setAttribute('src', String.raw`...`)
    # measured 0 because load patterns expect the quote right
    # after the call/assignment. Dropping the tag merges the two
    # spellings; a bare String.raw URL with no load context
    # stays uncounted.
    text = re.sub(r"\bString\.raw\s*`", "`", text)
    # cluster39: the counting alternation below tries ~100
    # branches at every position; on the shipped 3.4MB monaco
    # chunk that alone took >110s under load (measure_budget
    # scans ~15MB of shipped text), so the gate timed out
    # instead of giving a verdict. Every counted form carries
    # an external URL (or stun/turn) after the normalisations
    # above, and candidates are sparse (~100 in monaco), so
    # large texts count only merged +/-1KB windows around
    # each candidate. Small texts keep the exact whole-text
    # scan; in a large text a load whose context sits more
    # than 1KB from its URL is the bounded miss this trades
    # for a verdict at all.
    if len(text) > 262144:
        spans = []
        # Cheap superset trigger: every _EXT_URL spelling
        # carries a scheme+colon/ampersand, a doubled slash
        # (literal, backslash or entity), or stun/turn/wss.
        for m in re.finditer(
                r"https?[\t\r\n]*[:&]|wss?[\t\r\n]*[:&]"
                r"|//|\\\\|\\/|/\\"
                r"|&#0*47(?!\d)|&#x0*2f(?![0-9a-f])"
                r"|&sol|&bsol|['\"`](?:stun|turns?):",
                text, re.I):
            spans.append((max(0, m.start() - 1024),
                          min(len(text), m.end() + 1024)))
        if not spans:
            return 0
        merged = [list(spans[0])]
        for a, b in spans[1:]:
            if a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        return sum(_count_external_loads(text[a:b])
                   for a, b in merged)
    return _count_external_loads(text)


def _count_external_loads(text: str) -> int:
    count = len(re.findall(
        rf"<(?:[\w-]+:)?(?:script|link|img|iframe|video|audio|source|track|embed|input"
        rf"|frame|image|use|feimage|base|mpath|color-profile|cursor|bgsound|mglyph"
        rf"|definition-src|portal|fencedframe|webview|layer|ilayer|xml"
        rf"|square\w*logo|wide\w*logo"
        rf"|font-face-uri|tref|altglyph|glyphref)"
        rf"\b{_TAG_GAP}(?<!attribution)(?:src|xlink:href|href|poster)\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<object\b{_TAG_GAP}data\s*=\s*['\"]?\s*{_EXT_URL}"
        # cluster40: namespace-prefixed spellings (svg:image,
        # xhtml:img, math:mglyph) load like the bare tags and
        # measured 0; esi/xi include, the xml-stylesheet
        # processing instruction and webpack's public-path
        # assignment repoint/fetch off-origin likewise.
        rf"|<(?:esi|xi):include\b{_TAG_GAP}(?:src|alt|href)"
        rf"\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<?xml-stylesheet\b{_TAG_GAP}href\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\b(?:__webpack_public_path__|__webpack_require__\s*\.\s*p)"
        rf"\s*=\s*['\"`]\s*{_EXT_URL}"
        rf"|@import\s+['\"]\s*{_EXT_URL}"
        rf"|\b(?:import|importScripts|fetch|sendBeacon)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.open{_CALL_GAP}\(\s*['\"`][A-Za-z]+['\"`]\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:(?:window|self|globalThis)\s*\.\s*)?\(?(?:Shared)?Worker{_CALL_GAP}\)?\s*\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:(?:window|self|globalThis)\s*\.\s*)?\(?(?:WebSocketStream|WebSocket|EventSource|WebTransport)"
        rf"{_CALL_GAP}\)?\s*\(\s*['\"`]\s*"
        rf"(?:(?:https?|wss?)(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[]))|{_SLASH}{_SLASH})"
        # Remaining connection/submission forms (fix21): <form
        # action> submits off-origin, ping beacons fire on click,
        # .src/.href assignment and setAttribute load like the
        # attribute forms, new Request() feeds fetch -- all
        # measured 0 against the 0 budget.
        rf"|<form\b{_TAG_GAP}action\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\bping\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:(?:window|self|globalThis)\s*\.\s*)?\(?Request{_CALL_GAP}\)?\s*\(\s*['\"`]\s*{_EXT_URL}"
        # cluster29: a comment between the property and '=',
        # bracket notation (el['src'] = ...), and setAttribute
        # with a comment gap load exactly like .src = /
        # setAttribute('src', ...) and read 0.
        rf"|\.(?:src|href|poster|action|formAction|data|background"
        rf"|manifest|codebase|archive|serviceURI|object)(?:\s|/\*[^*]*\*/)*"
        rf"(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\[\s*['\"](?:attributionsrc|src|srcset|imagesrcset|href|poster|action|formAction|data"
        rf"|background|manifest|codebase|archive|ping)['\"]\s*\]"
        rf"\s*(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\bsetAttribute{_CALL_GAP}\(\s*['\"]"
        rf"(?:attributionsrc|src|srcset|imagesrcset|href|xlink:href|poster|action|formaction|data"
        rf"|background|manifest|codebase|archive|ping)['\"]\s*,"
        rf"\s*['\"`]\s*{_EXT_URL}"
        # cluster25: formaction overrides the form's own action,
        # background= loads like src, @import needs no space
        # before its string, .poster/.action assignment and
        # setAttribute('poster') load/submit like .src, and
        # new Audio()/worklet addModule() fetch code/media --
        # all measured 0 against the 0 budget. Browsers also
        # accept backslash slashes and an entity-encoded colon
        # in the scheme (see _SLASH/_EXT_URL above).
        rf"|<(?:button|input)\b{_TAG_GAP}formaction\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<[a-z][\w-]*\b{_TAG_GAP}\bbackground\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|@import\s*['\"]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:(?:window|self|globalThis)\s*\.\s*)?\(?Audio{_CALL_GAP}\)?\s*\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.addModule{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        # cluster26: <meta refresh> auto-navigates off-origin,
        # CSS image-set() takes a bare string (no url() wrapper),
        # RTC iceServers urls connect to stun/turn hosts, and a
        # JSON "src": "https://..." (PWA manifest icons) loads
        # like an attribute -- all measured 0 against the 0 budget.
        rf"|<meta\b(?={_TAG_GAP}http-equiv\s*=\s*['\"]?refresh\b)"
        rf"{_TAG_GAP}content\s*=\s*['\"][^'\"]*?(?:\burl\s*=\s*)?{_EXT_URL}"
        rf"|['\"`]\s*(?:stun|turns?):[A-Za-z0-9]"
        rf"|\"src\"\s*:\s*\"\s*{_EXT_URL}"
        # cluster27: a static import/export-from with an external
        # specifier loads the module off-origin; only the dynamic
        # import() form was counted.
        rf"|\bimport(?:\s|/\*[^*]*\*/)+"
        rf"(?:[^'\";()]*?\bfrom(?:\s|/\*[^*]*\*/)*)?['\"]\s*{_EXT_URL}"
        rf"|\bexport{_CALL_GAP}"
        rf"(?:\*(?:(?:\s|/\*[^*]*\*/)+as(?:\s|/\*[^*]*\*/)+\w+)?"
        rf"|\{{[^}}]*\}}){_CALL_GAP}"
        rf"from{_CALL_GAP}['\"]\s*{_EXT_URL}"
        # cluster28: serviceWorker.register fetches and installs
        # code off-origin; data/background/manifest/codebase/
        # archive load via setAttribute, property assignment, or
        # object/applet/html attributes; an msapplication tile /
        # config meta loads its content URL -- all measured 0
        # against the 0 budget. A comment between from and the
        # specifier (import/export) likewise read 0.
        rf"|\bserviceWorker\s*\.\s*register{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|<(?:object|applet)\b{_TAG_GAP}"
        rf"(?:codebase|archive|code)\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<html\b{_TAG_GAP}manifest\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<meta\b(?={_TAG_GAP}name\s*=\s*['\"]?msapplication-"
        rf"(?:TileImage|config)\b){_TAG_GAP}content\s*=\s*['\"]\s*{_EXT_URL}"
        # fix23: setAttributeNS (SVG href), literal location /
        # window.open navigation, JSON "url": precache entries
        # and CSS image() bare-string candidates load/connect
        # off-origin at a measured 0 against the 0 budget.
        rf"|\bsetAttributeNS{_CALL_GAP}"
        rf"\(\s*(?:null|['\"][^'\"]*['\"])\s*,"
        rf"\s*['\"](?:src|srcset|imagesrcset|href|xlink:href|poster|action|formaction"
        rf"|data|background|manifest|codebase|archive|ping)['\"]"
        rf"\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\blocation\s*(?:\|\||&&|\?\?)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\blocation\.(?:assign|replace){_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:window|self|globalThis|top|parent)\.open{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\"url\"\s*:\s*\"\s*{_EXT_URL}"
        rf"|\bimage\s*\(\s*['\"]\s*{_EXT_URL}"
        # fix24: bracket-notation calls load/navigate like the
        # dotted forms (window["open"](...),
        # navigator["sendBeacon"](...),
        # serviceWorker["register"](...)); SMIL <animate>/<set>
        # retargets href/src to an external value at runtime --
        # all measured 0 against the 0 budget.
        rf"|\b(?:window|self|globalThis|top|parent|navigator)\s*\[\s*['\"](?:open|sendBeacon)"
        rf"['\"]\s*\]{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bserviceWorker\s*\[\s*['\"]register['\"]\s*\]"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        # cluster30: cache.add fetches into the Cache API
        # (receiver named cache*, unlike Set/Map.add), axios
        # is an HTTP client by name, an unquoted src: object
        # prop is how compiled JSX/bundles spell an <img>
        # load, and a manifest start_url launches off-origin
        # -- all measured 0 against the 0 budget.
        rf"|\b\w*cache\w*\.add{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\baxios(?:\s*\.\s*\w+)?{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bsrc\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\"start_url\"\s*:\s*\"\s*{_EXT_URL}"
        rf"|<(?:animate|set)\b{_TAG_GAP}attributeName\s*=\s*['\"]?"
        rf"(?:xlink:)?(?:href|src)\b['\"]?{_TAG_GAP}"
        rf"(?:to|from|values)\s*=\s*['\"]?(?:[^'\";]*;\s*)?{_EXT_URL}"
        # fix25: bracket-notation calls load like the dotted
        # forms (window["fetch"], el['setAttribute']('src',...),
        # location['assign']); fetch.call(window, url) likewise.
        # Notification/showNotification icon/image/badge options
        # and navigator.fetchLater fetch off-origin; object
        # classid / applet object attributes name an external
        # implementation -- all measured 0 against the 0 budget.
        rf"|\b(?:window|self|globalThis|navigator)\s*\[\s*['\"]"
        rf"(?:fetch|importScripts|sendBeacon|fetchLater)['\"]\s*\]"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\[\s*['\"]setAttribute(?:NS)?['\"]\s*\]{_CALL_GAP}"
        rf"\(\s*(?:(?:null|['\"][^'\"]*['\"])\s*,\s*)?['\"]"
        rf"(?:attributionsrc|src|srcset|imagesrcset|href|xlink:href|poster|action|formaction|data"
        rf"|background|manifest|codebase|archive|ping)['\"]\s*,"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|\blocation\s*\[\s*['\"](?:assign|replace)['\"]\s*\]"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:fetch|sendBeacon|importScripts)\.call{_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bfetchLater{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:icon|image|badge)\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|<object\b{_TAG_GAP}classid\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<applet\b{_TAG_GAP}object\s*=\s*['\"]?\s*{_EXT_URL}"
        # fix26: bracket-notation constructors (new window["Worker"]),
        # .apply/.bind and bracket call/apply spellings of the
        # network APIs, Reflect.construct, srcset via bracket
        # assignment, and poster/imagesrcset/baseURL object props
        # (compiled JSX / axios configs; bare url:/action: props
        # stay uncounted, shipped index uses url: for a download
        # link) load
        # off-origin at a measured 0 against the 0 budget.
        rf"|\bnew(?:\s|/\*[^*]*\*/)+\(?(?:window|self|globalThis)"
        rf"\s*\[\s*['\"](?:Worker|SharedWorker|WebSocketStream|WebSocket|EventSource"
        rf"|WebTransport|Audio|Request)['\"]\s*\]{_CALL_GAP}\)?"
        rf"\s*\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bReflect\.construct{_CALL_GAP}\(\s*"
        rf"(?:(?:window|self|globalThis)\s*(?:\.\s*|\[\s*['\"]))?"
        rf"(?:Worker|SharedWorker|WebSocketStream|WebSocket|EventSource"
        rf"|WebTransport|Audio|Request)(?:['\"]\s*\])?\s*,"
        rf"\s*\[\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\b(?:fetch|sendBeacon|importScripts|fetchLater)\.apply"
        rf"{_CALL_GAP}\(\s*[^,()]+,\s*\[\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:fetch|sendBeacon|importScripts|fetchLater)\.bind"
        rf"{_CALL_GAP}\([^()]*\){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:fetch|sendBeacon|importScripts|fetchLater)\s*\[\s*"
        rf"['\"](?:call|apply)['\"]\s*\]{_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*\[?\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:window|self|globalThis|navigator)\s*\[\s*['\"]"
        rf"(?:fetch|sendBeacon|importScripts|fetchLater)['\"]\s*\]"
        rf"\s*\.\s*(?:call|apply){_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*\[?\s*['\"`]\s*{_EXT_URL}"
        rf"|\[\s*['\"](?:srcset|imagesrcset)['\"]\s*\]"
        rf"\s*(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:poster|imagesrcset|srcset|baseURL)"
        rf"\s*:\s*['\"`]\s*{_EXT_URL}"
        # fix27: a parenthesised callee ((fetch)(...),
        # (window.open)(...)), self/top/parent.open, the
        # WebSocketStream constructor, a srcset object prop
        # (compiled JSX), a manifest share_target/file_handlers
        # "action": target, and .classid assignment load/connect
        # off-origin at a measured 0 against the 0 budget.
        rf"|\(\s*(?:fetch|sendBeacon|importScripts|fetchLater)"
        rf"\s*\){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\(\s*(?:window|self|globalThis|top|parent)\s*\.\s*open"
        rf"\s*\){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\"(?:srcset|action)\"\s*:\s*\"\s*{_EXT_URL}"
        rf"|\.classid(?:\s|/\*[^*]*\*/)*(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        # cluster31: indirect assignment loads like .src = --
        # Reflect.set(img, "src", url) and
        # Object.defineProperty(img, "src", {value: url}) /
        # defineProperties({src: {value: url}}) set the same
        # loading property without an assignment or setAttribute
        # spelling; $.getScript/$.getJSON are load-by-name like
        # axios (bare $.ajax/$.get stay uncounted, generic verbs);
        # legacy <menuitem>/<command> icon= loads its icon --
        # all measured 0 against the 0 budget.
        rf"|\bReflect\.set{_CALL_GAP}\(\s*[^,()]+,\s*['\"]"
        rf"(?:attributionsrc|src|srcset|imagesrcset|href|poster|action|formAction|data"
        rf"|background|manifest|codebase|archive|ping)['\"]\s*,"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:Object|Reflect)\.defineProperty{_CALL_GAP}\(\s*[^,()]+,\s*['\"]"
        rf"(?:attributionsrc|src|srcset|imagesrcset|href|poster|action|formAction|data"
        rf"|background|manifest|codebase|archive|ping)['\"]\s*,"
        rf"\s*\{{[^{{}}]*?\bvalue\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bObject\.defineProperties{_CALL_GAP}\(\s*[^,()]+,"
        rf"\s*\{{[^{{}}]*?\b(?:src|srcset|imagesrcset|href|poster"
        rf"|action|formAction|data|background|manifest|codebase"
        rf"|archive|ping)\s*:\s*\{{[^{{}}]*?\bvalue\s*:"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|(?:\$|jQuery)\s*\.\s*(?:getScript|getJSON)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|<(?:menuitem|command)\b{_TAG_GAP}icon\s*=\s*['\"]?\s*{_EXT_URL}"
        # cluster32: Reflect.apply(fetch, window, [url]) calls the
        # network API with no call spelling on fetch itself;
        # backgroundFetch.fetch(id, url) fetches off-origin in the
        # background; ky is an HTTP client by name like axios and
        # $(sel).load(url) loads an HTML fragment like getScript;
        # legacy <isindex action> submits off-origin -- all
        # measured 0 against the 0 budget.
        rf"|\bReflect\.apply{_CALL_GAP}\(\s*"
        rf"(?:(?:window|self|globalThis|top|parent)\s*\.\s*open"
        rf"|(?:(?:window|self|globalThis|navigator)\s*\.\s*)?"
        rf"(?:fetch|sendBeacon|importScripts|fetchLater))\s*,"
        rf"\s*[^,()]+,\s*\[\s*['\"`]\s*{_EXT_URL}"
        rf"|\bbackgroundFetch\s*(?:\.\s*fetch|\[\s*['\"]fetch['\"]\s*\])"
        rf"{_CALL_GAP}\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bky(?:\s*\.\s*\w+)?{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|(?:\$|jQuery)\s*\([^()]*\)\s*\.\s*load"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|<isindex\b{_TAG_GAP}action\s*=\s*['\"]?\s*{_EXT_URL}"
        # fix28: a literal URL array fed to forEach/map(fetch)
        # fetches every entry; Response.redirect and the
        # service-worker clients.openWindow/client.navigate
        # navigate off-origin; location.host/hostname
        # assignment moves the page to another host; a
        # <param name=movie/src> value names the plugin
        # payload; require() of an absolute URL fetches it in
        # AMD/Node-style loaders -- all measured 0 against the
        # 0 budget.
        rf"|\[\s*['\"`]\s*{_EXT_URL}[^\]]*\]\s*\.\s*(?:forEach|map)"
        rf"{_CALL_GAP}\(\s*(?:fetch|sendBeacon)\b"
        rf"|\bResponse\.redirect{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bclients\.openWindow{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bclients?\.navigate{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\blocation\.(?:host|hostname)(?:\s|/\*[^*]*\*/)*"
        rf"(?:\|\||&&|\?\?)?=\s*['\"`][A-Za-z0-9][A-Za-z0-9.-]*['\"`]"
        rf"|<param\b{_TAG_GAP}name\s*=\s*['\"]?"
        rf"(?:movie|src|code|archive|data|source|image|url|filename"
        rf"|qtsrc|target|mrl)['\"]?"
        rf"{_TAG_GAP}value\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|<param\b{_TAG_GAP}value\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"{_TAG_GAP}name\s*=\s*['\"]?(?:movie|src|code|archive|data"
        rf"|source|image|url|filename|qtsrc|target|mrl)['\"]?"
        rf"|\brequire{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        # cluster33: a bound URL loads when the bound function is
        # later called (fetch.bind(null, url) measured 0; only the
        # bind(...)(url) spelling counted); Reflect.apply with a
        # navigator.sendBeacon/fetchLater callee and
        # Reflect.construct with a qualified constructor
        # (window.Worker) likewise (fix28 covered the other
        # qualified Reflect.apply callees and require());
        # requirejs with a single external string loads that
        # module (only the AMD array form counted); got /
        # superagent / needle are HTTP clients by name like
        # axios/ky, needle(method, url) and undici.request /
        # http.get / https.get fetch by name too; an axios/got
        # config object ({url: ...}) carries the URL with no
        # string first argument (bare url: props stay uncounted,
        # shipped index uses url: for a download link); loadjs /
        # $script are script loaders by name like getScript --
        # all measured 0 against the 0 budget.
        rf"|\b(?:fetch|sendBeacon|importScripts|fetchLater)\.bind"
        rf"{_CALL_GAP}\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bReflect\.apply{_CALL_GAP}\(\s*navigator\s*\.\s*"
        rf"(?:sendBeacon|fetchLater)\s*,"
        rf"\s*[^,()]+,\s*\[\s*['\"`]\s*{_EXT_URL}"
        rf"|\bReflect\.construct{_CALL_GAP}\(\s*"
        rf"(?:window|self|globalThis)\s*\.\s*"
        rf"(?:Worker|SharedWorker|WebSocketStream|WebSocket"
        rf"|EventSource|WebTransport|Audio|Request)\s*,"
        rf"\s*\[\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\brequirejs{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:got|superagent|needle)(?:\s*\.\s*\w+)?"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bneedle{_CALL_GAP}\(\s*['\"`][A-Za-z]+['\"`]\s*,"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|\bundici\s*\.\s*(?:request|stream|pipeline|connect)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bhttps?\s*\.\s*(?:get|request)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:axios|got)(?:\s*\.\s*\w+)?{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|(?:\bloadjs|\$script){_CALL_GAP}"
        rf"\(\s*\[?\s*['\"`]\s*{_EXT_URL}"
        # fix29: logical/compound assignment loads like plain
        # assignment (img.src ||= ..., el['src'] ??= ...,
        # location.href ||= ..., img.srcset ||= ... via the
        # srcset candidate scan below) and measured 0 because
        # every assignment pattern required a bare '='.
        # <fencedframe>/<webview> src load a document like
        # <iframe>; Reflect.defineProperty sets the same
        # loading property as Object.defineProperty;
        # Reflect.construct(globalThis['Worker'], [...]) hides
        # the constructor behind a bracket qualifier and
        # Reflect.apply(window.open, ...) the callee;
        # ofetch/wretch/redaxios are HTTP clients by name like
        # axios/ky (got/superagent/undici already counted by
        # cluster33); a destructuring [img.src] = ['https://...']
        # assigns the loading property with no '=' next to it --
        # all measured 0 against the 0 budget.
        rf"|\b(?:ofetch|wretch|redaxios|unfetch)(?:\s*\.\s*\w+)?"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\[\s*[^,\]]*?\.(?:src|href|poster|action|formAction|data"
        rf"|background|manifest|codebase|archive|serviceURI)\s*\]"
        rf"\s*=\s*\[\s*['\"`]\s*{_EXT_URL}"
        # cluster34: an unquoted type=importmap/speculationrules
        # block (below) maps/prerenders off-origin like the
        # quoted spelling; bracket XHR open (x['open']('GET',
        # url)) and this['fetch'] load like the dotted forms;
        # navigation.navigate moves the page off-origin like
        # location.assign; socket.io io()/io.connect, SockJS,
        # mqtt.connect and Stomp.client connect by name like
        # WebSocket; importShim loads a module like import() --
        # all measured 0 against the 0 budget.
        rf"|\[\s*['\"]open['\"]\s*\]{_CALL_GAP}"
        rf"\(\s*['\"`][A-Za-z]+['\"`]\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bthis\s*\[\s*['\"]"
        rf"(?:fetch|importScripts|sendBeacon|fetchLater)['\"]\s*\]"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnavigation\s*(?:\.\s*navigate|\[\s*['\"]navigate['\"]\s*\])"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bio(?:\s*\.\s*connect)?{_CALL_GAP}"
        rf"\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+SockJS{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bmqtt\s*\.\s*connect{_CALL_GAP}"
        rf"\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bStomp\s*\.\s*client{_CALL_GAP}"
        rf"\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bimportShim{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        # cluster35: bare open(url) is window.open with the
        # receiver implicit; a FontFace source url() is a font
        # load the woff2 exclusion in the CSS url() scan below
        # dropped; .dynsrc/.lowsrc assignment loads like .src;
        # msapplication tile-logo / notification polling-uri /
        # starturl metas load/launch their content URL (only
        # TileImage/config counted); PresentationRequest loads
        # the receiver page; a FedCM configURL fetches the IdP
        # config; d3 loaders, $http (config-object and verb
        # forms; $http.get already matched http.get), pdf.js
        # getDocument, Leaflet tileLayer, Hls loadSource,
        # loadScript by name, Reflect.get(window, 'fetch')(...)
        # and vegaEmbed fetch by name like axios/getScript; a
        # jwplayer setup file: names the media -- all measured
        # 0 against the 0 budget.
        rf"|(?<![\w$.])open{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+FontFace{_CALL_GAP}"
        rf"\(\s*['\"`][^'\"`]*['\"`]\s*,\s*['\"`]\s*"
        rf"(?:url\(\s*['\"]?\s*)?{_EXT_URL}"
        rf"|\.(?:dynsrc|lowsrc)(?:\s|/\*[^*]*\*/)*"
        rf"(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|<meta\b(?={_TAG_GAP}name\s*=\s*['\"]?msapplication-"
        rf"(?:[\w-]*logo|notification|starturl)\b)"
        rf"{_TAG_GAP}content\s*=\s*['\"][^'\"]*?{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+PresentationRequest"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bconfigURL\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bd3\s*\.\s*(?:json|csv|tsv|text|xml|html|image"
        rf"|blob|buffer){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\$http(?:\s*\.\s*\w+)?{_CALL_GAP}"
        rf"\(\s*(?:['\"`]\s*{_EXT_URL}"
        rf"|\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL})"
        rf"|\b(?:pdfjsLib|PDFJS)\s*\.\s*getDocument{_CALL_GAP}"
        rf"\(\s*(?:['\"`]\s*{_EXT_URL}"
        rf"|\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL})"
        rf"|\btileLayer(?:\s*\.\s*\w+)?{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.loadSource{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bloadScript{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bReflect\.get{_CALL_GAP}\("
        rf"\s*(?:window|self|globalThis|navigator)\s*,\s*['\"]"
        rf"(?:fetch|sendBeacon|importScripts|fetchLater|open)"
        rf"['\"]\s*\){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bvegaEmbed{_CALL_GAP}\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bjwplayer{_CALL_GAP}\([^()]*\)\s*\.\s*(?:setup|load)"
        rf"{_CALL_GAP}\(\s*\{{[^{{}}]*?\bfile\s*:\s*['\"`]\s*{_EXT_URL}"
        # cluster36: an attributionsrc attribute/assignment fires
        # an Attribution Reporting registration request to its
        # URL on any tag (<a attributionsrc> measured 0; on
        # <img> it only counted by accident via the src
        # substring, now fenced by the lookbehind above so it
        # counts exactly once); Protected Audience
        # bidding/decision/trusted-signals/daily-update logic
        # URLs and sharedStorage.selectURL candidates (below)
        # are fetched by the browser; $LAB.script / Modernizr
        # .load / head.load / yepnope / Basket.require are
        # script loaders by name like loadjs/getScript and a
        # requirejs.config paths map (below) resolves module
        # names off-origin; THREE-style *Loader().load,
        # SceneLoader.ImportMesh, Tone.Player/Buffer, dash.js
        # initialize(el, url), Clappr source:, Vimeo.Player
        # url:, jwplayer load({file:}) and a .src(url) call
        # (video.js) fetch media/models by name; gapi
        # discoveryDocs (below) / gapi.client.load,
        # google.visualization.Query, Papa.parse with
        # download:true, a Highcharts csvURL, any receiver's
        # .getJSON/.getScript (only $/jQuery counted),
        # leaflet-omnivore loaders and a deck.gl *Layer data:
        # URL fetch data by name; PouchDB remote, Phoenix
        # .Socket, ActionCable.createConsumer, Primus,
        # Faye.Client, ReconnectingWebSocket/EventSource,
        # MozWebSocket and Gun peers (below) connect by name
        # like WebSocket/io(); legacy <layer>/<ilayer>/<xml
        # src> load like <iframe>; a Sentry dsn: is the
        # endpoint events are sent to, a mapbox/maplibre
        # style: URL is fetched as the map style, a
        # FederatedCredential provider: names the IdP, and
        # workbox addToCacheList entries (below) are fetched
        # into the precache like precacheAndRoute -- all
        # measured 0 against the 0 budget. System.import and
        # signalR withUrl already counted via the import() /
        # CSS url() spellings; bare loader.load / player.load
        # and $.ajax/$.get stay uncounted (generic verbs);
        # a receiver named *loader loading a URL counts.
        rf"|\battributionsrc\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\b(?:biddingLogicURL|decisionLogicURL"
        rf"|trustedBiddingSignalsURL|trustedScoringSignalsURL"
        rf"|dailyUpdateURL)\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|(?:\$LAB\s*\.\s*script|Modernizr\s*\.\s*load"
        rf"|head\s*\.\s*(?:load|js)|yepnope){_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\byepnope{_CALL_GAP}\(\s*\{{[^{{}}]*?\bload\s*:"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|\bBasket\s*\.\s*require{_CALL_GAP}\(\s*\{{[^{{}}]*?"
        rf"\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\b\w*Loader\w*{_CALL_GAP}\([^()]*\)\s*\.\s*load"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bSceneLoader\s*\.\s*(?:ImportMesh|Append|Load"
        rf"|ImportAnimations)(?:Async)?{_CALL_GAP}\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+Tone\s*\.\s*"
        rf"(?:Player|Buffer|GrainPlayer){_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bdashjs\b[^;]{{0,80}}?\.\s*initialize{_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bClappr\s*\.\s*Player{_CALL_GAP}\(\s*\{{[^{{}}]*?"
        rf"\bsource\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bVimeo\s*\.\s*Player{_CALL_GAP}\(\s*[^,()]+,"
        rf"\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\.src{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bgapi\s*\.\s*client\s*\.\s*load{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bvisualization\s*\.\s*Query{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bPapa\s*\.\s*parse{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"[^;]{{0,120}}?\bdownload\s*:\s*true"
        rf"|\bcsvURL\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|(?<!\$)(?<!jQuery)\.\s*(?:getJSON|getScript)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bomnivore\s*\.\s*\w+{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+\w+Layer{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bdata\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+PouchDB{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bPhoenix\s*\.\s*Socket{_CALL_GAP}\(\s*['\"`]\s*(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bcreateConsumer{_CALL_GAP}\(\s*['\"`]\s*(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+Primus{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bFaye\s*\.\s*Client{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+Reconnecting"
        rf"(?:WebSocket|EventSource){_CALL_GAP}\(\s*['\"`]\s*(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+MozWebSocket{_CALL_GAP}"
        rf"\(\s*['\"`]\s*(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bdsn\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:mapboxgl|maplibregl)\s*\.\s*Map{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bstyle\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bFederatedCredential{_CALL_GAP}\(\s*\{{[^{{}}]*?"
        rf"\bprovider\s*:\s*['\"`]\s*{_EXT_URL}"
        # cluster37: a hyphenated custom element loads its
        # src/poster/icon/url/config/model/file/source/endpoint
        # attribute like <img src> (model-viewer, lottie-player,
        # amp-img/amp-list/amp-analytics, turbo-frame,
        # spline-viewer all measured 0; only listed native tags
        # counted); an AMP action-xhr submits off-origin; HTMX
        # hx-get/post/put/patch/delete (and data-hx- spellings)
        # fetch and hx-ws/hx-sse connect off-origin; JSX brace,
        # Vue/Alpine :src, Angular [attr.src] and Lit .src=${}
        # literal bindings load like the plain attribute;
        # jQuery/Zepto .attr/.prop setters and an SVG
        # href.baseVal assignment set the loading property with
        # no assignment/setAttribute spelling; a FontFace source
        # with local() first still fetches its url() face (the
        # CSS url() scan drops woff2); a parenthesised qualified
        # constructor (new (window.Worker)(...)) constructs like
        # the dotted form; *Loader().loadAsync, map
        # setStyle/addSource tiles/loadImage, Leaflet
        # iconUrl/imageOverlay/videoOverlay, OpenLayers source
        # url props, Cesium DataSource.load /
        # UrlTemplateImageryProvider / Model.fromGltf,
        # tf.loadLayersModel/loadGraphModel,
        # ort.InferenceSession.create, faceapi loadFromUri, a
        # Howl src array (below), Unity dataUrl/frameworkUrl/
        # codeUrl/streamingAssetsUrl + UnityLoader.instantiate,
        # swfobject.embedSWF, PDFObject.embed, shaka Player
        # load, Babylon Tools.LoadFile, registerProtocolHandler,
        # ky/got prefixUrl, an axios defaults.baseURL
        # assignment, Ext.Ajax.request / dojo.xhrGet / Ajax
        # .Request/.Updater config and call forms fetch/connect
        # by name like axios/getScript; lazy-load data-bg/
        # data-bgset (below)/data-original/data-zoom-image, a
        # Stimulus data-*-url-value and data-endpoint/data-*-url
        # config attributes name the deferred load; manifest
        # edge_side_panel default_path / note_taking
        # new_note_url launch off-origin; a markdown image
        # loads when rendered -- all measured 0 against the 0
        # budget. loadFromUrl already counted via the CSS url()
        # spelling; bare $.ajax/$.get and <a href> navigation
        # stay uncounted.
        rf"|<[a-z][\w]*-[\w-]*\b{_TAG_GAP}"
        rf"(?:src|poster|icon|(?<!data-)url|config|model|file|source"
        rf"|endpoint|environment-image|skybox-image)"
        rf"\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\baction-xhr\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\b(?:data-)?hx-(?:get|post|put|patch|delete)"
        rf"\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\b(?:data-)?hx-(?:ws|sse)\s*=\s*['\"]?\s*connect\s*:\s*"
        rf"(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\b(?:src|href|poster|action|formAction|data|background"
        rf"|manifest|codebase|archive|ping|attributionsrc)"
        rf"\s*=\s*\{{\s*['\"`]\s*{_EXT_URL}"
        rf"|[:\[]\s*(?:attr\.)?(?:src|href|poster|action|formaction"
        rf"|data|background|manifest|codebase|archive|ping)\]?\s*="
        rf"\s*['\"]\s*['\"`]\s*{_EXT_URL}"
        rf"|\.(?:src|href|poster|action|formAction|data|background"
        rf"|manifest|codebase|archive)\s*=\s*\$\{{\s*['\"`]\s*{_EXT_URL}"
        rf"|\.(?:attr|prop){_CALL_GAP}\(\s*['\"](?:src|href|poster"
        rf"|action|formaction|data|background|manifest|codebase|archive"
        rf"|ping|attributionsrc)['\"]\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\.baseVal(?:\s|/\*[^*]*\*/)*"
        rf"(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+FontFace{_CALL_GAP}"
        rf"\(\s*['\"`][^'\"`]*['\"`]\s*,\s*['\"`][^'\"`]*?"
        rf"url\(\s*['\"]?\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+\(\s*"
        rf"(?:window|self|globalThis)\s*\.\s*"
        rf"(?:Worker|SharedWorker|WebSocketStream|WebSocket|EventSource"
        rf"|WebTransport|Audio|Request|PresentationRequest|SockJS|Primus"
        rf"|PouchDB|ReconnectingWebSocket|ReconnectingEventSource"
        rf"|MozWebSocket)\s*\){_CALL_GAP}\(\s*['\"`]\s*"
        rf"(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\b\w*Loader\w*{_CALL_GAP}\([^()]*\)\s*\.\s*loadAsync"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.\s*(?:setStyle|loadImage){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\biconUrl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bL\s*\.\s*(?:imageOverlay|videoOverlay|svgOverlay)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:XYZ|OSM|ImageStatic|VectorSource"
        rf"|TileWMS|ImageWMS|WMTS|TileArcGISRest|ImageArcGISRest"
        rf"|TileJSON|OGCMapTile|OGCVectorTile|IIIF|Zoomify|GeoTIFF"
        rf"|VectorTile|UTFGrid)"
        rf"{_CALL_GAP}\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bCesium\s*\.\s*\w*DataSource\s*\.\s*load"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bCesium\s*\.\s*(?:UrlTemplateImageryProvider|Model)"
        rf"(?:\s*\.\s*fromGltf)?{_CALL_GAP}\(\s*\{{[^{{}}]*?"
        rf"\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\btf\s*\.\s*(?:loadLayersModel|loadGraphModel)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bort\s*\.\s*InferenceSession\s*\.\s*create"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.\s*loadFromUri{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:dataUrl|frameworkUrl|codeUrl|streamingAssetsUrl)"
        rf"\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bUnityLoader\s*\.\s*instantiate{_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bswfobject\s*\.\s*embedSWF{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bPDFObject\s*\.\s*embed{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bshaka\s*\.\s*Player{_CALL_GAP}\([^()]*\)\s*\.\s*load"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bTools\s*\.\s*(?:LoadFile|LoadFileAsync)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bregisterProtocolHandler{_CALL_GAP}"
        rf"\(\s*['\"`][^'\"`]*['\"`]\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\bprefixUrl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\.\s*baseURL(?:\s|/\*[^*]*\*/)*"
        rf"(?:\|\||&&|\?\?|\+)?=\s*['\"`]\s*{_EXT_URL}"
        rf"|\bExt\s*\.\s*Ajax\s*\.\s*request{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bdojo\s*\.\s*(?:xhrGet|xhrPost|xhrPut|xhrDelete)"
        rf"{_CALL_GAP}\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+Ajax\s*\.\s*(?:Request|Updater)"
        rf"{_CALL_GAP}\(\s*(?:[^,()]+,\s*)?['\"`]\s*{_EXT_URL}"
        rf"|\bdata-(?:bg|original|zoom-image|large|full|hires|retina)"
        rf"\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\bdata-[\w-]*-url-value\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\bdata-(?:endpoint|api-url|fetch-url|remote-url|load-url"
        rf"|action-url|submit-url|upload-url|stream-url|socket-url"
        rf"|ws-url|sse-url|graphql-endpoint|webhook-url|embed-url)"
        rf"\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\"(?:default_path|new_note_url)\"\s*:\s*\"\s*{_EXT_URL}"
        rf"|!\[[^\]]*\]\(\s*{_EXT_URL}"
        # cluster38: a meta og:/twitter: share image/video/player
        # is fetched by crawlers/previewers like the msapplication
        # tile; analytics/flag/ML endpoint props (api_host,
        # serverUrl, transport_url, apiHost, streamUrl, proxyUrl,
        # endpointUrl, indexURL, modelAssetPath, jsonUrl/atlasUrl,
        # tileUrl, databaseURL, graphqlEndpoint, backendUrl,
        # ffmpeg coreURL/wasmURL/workerURL) and
        # wasmPaths/remoteHost/serverURL assignments name the
        # off-origin endpoint with no load spelling; a
        # PaymentRequest supportedMethods URL, a Protected
        # Audience seller/owner origin and a sharedStorage
        # createWorklet module are fetched by the browser;
        # Apollo/HttpLink/WebSocketLink uri, GraphQLClient /
        # SubscriptionClient, supabase-style createClient (string
        # and urql/graphql-ws config-url forms), PocketBase,
        # createDirectus, Appwrite setEndpoint, getDatabase,
        # Matomo setTrackerUrl and RudderStack load connect by
        # name like axios; Phaser this.load.* , PIXI
        # Assets.load/Texture.from/Sprite.from/Loader.add, a
        # named *Loader receiver's load/loadAsync (bare loader.load
        # stays uncounted), paper importSVG, createjs
        # loadFile/loadManifest/Sound.registerSound, lottie
        # loadAnimation path, Live2DModel.from, Babylon
        # Texture/CubeTexture/VideoTexture/Sound and AssetsManager
        # add*Task, three-style setDecoderPath/setTranscoderPath/
        # setLibraryPath/setResourcePath/setPath, a map addSource
        # geojson data string / setGlyphs / setSprite, an ArcGIS
        # *Layer url prop, a Cesium imagery/terrain provider url
        # (UrlTemplate already counted), dash.js attachSource,
        # wavesurfer load / WaveSurfer.create url, SC.Widget load,
        # a jwplayer playlist file, a Tone.Sampler urls map,
        # pyodide loadPackage, micropip.install,
        # tf.io.browserHTTPRequest / tf.data.csv, MediaPipe
        # FilesetResolver.for*Tasks, Teachable Machine tm*.load,
        # ml5.* and KerasJS filepath fetch by name like
        # getScript; model-viewer environment-image/skybox-image
        # load like its src (ar-src already counted via the src
        # substring); a plain data-url/data-href config attribute
        # names the deferred load; Turbo.visit, htmx.ajax,
        # InAppBrowser.open, shell.openExternal and
        # showModalDialog navigate/load off-origin;
        # request.get/post/... is an HTTP client by name,
        # fetchEventSource/fetchFile/eio.Socket/createCable/
        # Centrifuge/EventSourcePolyfill connect by name, and
        # Ollama/MeiliSearch host, QdrantClient url, ChromaClient
        # path and an Emscripten/sql.js locateFile returning a
        # CDN prefix fetch by name -- all measured 0 against the
        # 0 budget. head profile, blockquote cite and img
        # longdesc are not fetched and stay uncounted; bare
        # $.ajax/$.get and <a href> navigation stay uncounted.
        rf"|<meta\b(?={_TAG_GAP}(?:property|name)\s*=\s*['\"]?"
        rf"(?:og:(?:image|video|audio)(?::(?:url|secure_url))?"
        rf"|twitter:(?:image|player(?::stream)?))\b)"
        rf"{_TAG_GAP}content\s*=\s*['\"]\s*{_EXT_URL}"
        rf"|\b(?:api_host|serverUrl|transport_url|apiHost|streamUrl"
        rf"|eventsUrl|proxyUrl|endpointUrl|indexURL|modelAssetPath"
        rf"|jsonUrl|atlasUrl|tileUrl|databaseURL|graphqlEndpoint"
        rf"|backendUrl|coreURL|wasmURL|workerURL"
        rf"|mainScriptUrlOrBlob)\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bsupportedMethods\s*:\s*\[?\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:wasmPaths|remoteHost|serverURL)\s*[:=]\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:servers|brokerURL)\s*:\s*\[?\s*['\"`](?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\.createWorklet{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:runAdAuction|joinAdInterestGroup){_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\b(?:seller|owner)\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:ApolloClient|HttpLink|WebSocketLink|createHttpLink)"
        rf"{_CALL_GAP}\(\s*\{{[^{{}}]*?\buri\s*:\s*['\"`]\s*"
        rf"(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:GraphQLClient|PocketBase"
        rf"|ConvexReactClient|ConvexClient|Centrifuge"
        rf"|EventSourcePolyfill|SubscriptionClient)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\b(?:createClient|createDirectus|createCable){_CALL_GAP}"
        rf"\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bcreateClient{_CALL_GAP}\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*"
        rf"(?:{_EXT_URL}|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\.setEndpoint{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bgetDatabase{_CALL_GAP}\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|['\"]setTrackerUrl['\"]\s*,\s*['\"`]\s*{_EXT_URL}"
        rf"|\brudderanalytics\s*\.\s*load{_CALL_GAP}"
        rf"\(\s*[^,()]+,\s*['\"`]\s*{_EXT_URL}"
        rf"|\.load\.(?!setBaseURL\b|setPath\b)\w+{_CALL_GAP}\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\b(?:PIXI\s*\.\s*)?(?:Assets\s*\.\s*load|Texture\s*\.\s*from"
        rf"|Sprite\s*\.\s*from|BaseTexture\s*\.\s*from)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b[A-Za-z]\w*[Ll]oader\w*\s*\.\s*(?:load|loadAsync)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b\w*Loader\w*{_CALL_GAP}\([^()]*\)\s*\.\s*add"
        rf"{_CALL_GAP}\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\bLoader\s*\.\s*shared\s*\.\s*add{_CALL_GAP}"
        rf"\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\.(?:importSVG|loadFile|loadManifest|attachSource)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bSound\s*\.\s*registerSounds?{_CALL_GAP}"
        rf"\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\b(?:lottie|bodymovin)\s*\.\s*loadAnimation{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bpath\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bLive2DModel\s*\.\s*from{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bBABYLON\s*\.\s*(?:Texture|CubeTexture|VideoTexture|Sound)"
        rf"{_CALL_GAP}\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\.add\w+Task{_CALL_GAP}\([^()]*?['\"`]\s*{_EXT_URL}"
        rf"|\.(?:setDecoderPath|setTranscoderPath|setLibraryPath"
        rf"|setResourcePath|setPath){_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.addSource{_CALL_GAP}\(\s*[^,()]+,\s*\{{[^{{}}]*?"
        rf"\bdata\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\.(?:setGlyphs|setSprite|loadSprite){_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+\w*Layer{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bCesium\s*\.\s*(?!UrlTemplateImageryProvider)\w*"
        rf"(?:Imagery|Terrain)Provider{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bwavesurfer\s*\.\s*load{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bWaveSurfer\s*\.\s*create{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bSC\s*\.\s*Widget{_CALL_GAP}\([^()]*\)\s*\.\s*load"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bjwplayer\b[^;]{{0,120}}?\bplaylist\b[^;]{{0,120}}?"
        rf"\bfile\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bTone\s*\.\s*Sampler\b[^;]{{0,200}}?['\"`]\s*{_EXT_URL}"
        rf"|\.loadPackage{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bmicropip\s*\.\s*install{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\b(?:browserHTTPRequest|fetchEventSource|fetchFile)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\btf\s*\.\s*data\s*\.\s*csv{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bFilesetResolver\s*\.\s*for\w+Tasks{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\btm(?:Image|Pose|Audio)\s*\.\s*load{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bml5\s*\.\s*\w+{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bKerasJS\s*\.\s*Model{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bfilepath\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bdata-(?:url|href)\s*=\s*['\"]?\s*{_EXT_URL}"
        rf"|\bTurbo\s*\.\s*visit{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bhtmx\s*\.\s*ajax{_CALL_GAP}\(\s*['\"`][A-Za-z]+['\"`]\s*,"
        rf"\s*['\"`]\s*{_EXT_URL}"
        rf"|\bInAppBrowser\s*\.\s*open{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\.openExternal{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\bshow(?:Modal|Modeless)Dialog{_CALL_GAP}"
        rf"\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\brequest\s*\.\s*(?:get|post|put|patch|delete|head)"
        rf"{_CALL_GAP}\(\s*['\"`]\s*{_EXT_URL}"
        rf"|\beio\s*\.\s*Socket{_CALL_GAP}\(\s*['\"`]\s*(?:{_EXT_URL}"
        rf"|wss?(?::(?:{_SLASH}(?:{_SLASH})?)?(?=[A-Za-z0-9\[])))"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+(?:Ollama|MeiliSearch){_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bhost\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+QdrantClient{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\burl\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\bnew(?:\s|/\*[^*]*\*/)+ChromaClient{_CALL_GAP}"
        rf"\(\s*\{{[^{{}}]*?\bpath\s*:\s*['\"`]\s*{_EXT_URL}"
        rf"|\blocateFile\b[^;]{{0,80}}?['\"`]\s*{_EXT_URL}",
        text, re.I))
    # cluster26: importmap/speculationrules script bodies map
    # module names / prerender targets to URLs in JSON -- an
    # external mapping loads/prerenders off-origin while the
    # <script> tag itself has no src to count.
    for block in re.findall(
            r"<script\b[^>]*type\s*=\s*['\"]?"
            r"(?:importmap|speculationrules)\b['\"]?[^>]*>(.*?)</script>",
            text, re.I | re.S):
        count += len(re.findall(rf"['\"]\s*{_EXT_URL}", block, re.I))
    # image-set() candidates are bare strings; count every
    # external candidate, not only the first (cluster26).
    for block in re.findall(r"\bimage-set\s*\(([^)]*)\)", text, re.I):
        count += len(re.findall(rf"['\"]\s*{_EXT_URL}", block, re.I))
    # Cache.addAll([...]) fetches every listed URL into the
    # cache; an external entry measured 0 (fix24). Bare .add()
    # stays uncounted: Set/Map.add of a URL string is not a load.
    for block in re.findall(rf"\.addAll{_CALL_GAP}\(\s*\[([^\]]*)\]",
                            text):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    # AMD define/require/requirejs take a dependency array; an
    # external entry loads that module off-origin and measured 0
    # (cluster31). Local entries stay uncounted.
    for block in re.findall(
            rf"\b(?:define|requirejs|require){_CALL_GAP}\("
            rf"(?:\s*['\"][^'\"]*['\"]\s*,)?\s*\[([^\]]*)\]",
            text):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    # cluster35: workbox precacheAndRoute([{url: ...}]) fetches
    # every entry into the precache; the unquoted url: prop
    # measured 0 (bare url: props stay uncounted elsewhere,
    # shipped index uses url: for a download link).
    for block in re.findall(
            rf"\b(?:precacheAndRoute|addToCacheList){_CALL_GAP}\(\s*\[([^\]]*)\]",
            text):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    # cluster36: sharedStorage.selectURL candidates, a
    # requirejs.config paths map, gapi discoveryDocs and Gun
    # peers carry their URLs in a list/map with no load
    # spelling on the URL itself; an external entry is
    # fetched/connected to off-origin and measured 0.
    for block in re.findall(
            rf"\bselectURL{_CALL_GAP}\([^()]*?\[([^\]]*)\]",
            text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(
            rf"\b(?:requirejs|require)\s*\.\s*config{_CALL_GAP}"
            rf"\(\s*\{{[^{{}}]*?\bpaths\s*:\s*\{{([^{{}}]*)\}}",
            text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(
            r"\bdiscoveryDocs\s*:\s*\[([^\]]*)\]", text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(
            r"\bpeers\s*:\s*\[([^\]]*)\]", text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    # cluster37: a map addSource tiles array, a Howl src array
    # and data-bgset candidates carry their URLs in a list with
    # no load spelling on the URL itself; an external entry is
    # fetched off-origin and measured 0.
    for block in re.findall(
            r"\btiles\s*:\s*\[([^\]]*)\]", text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(
            rf"\bHowl{_CALL_GAP}\(\s*\{{[^{{}}]*?\bsrc\s*:\s*\[([^\]]*)\]",
            text, re.I):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for quoted, bare in re.findall(
            r"\bdata-bgset\s*=\s*(?:['\"]([^'\"]*)|([^\s>]+))",
            text, re.I):
        value = quoted or bare
        count += sum(
            1 for cand in value.split(",")
            if re.match(rf"\s*{_EXT_URL}", cand.strip(), re.I))

    # cluster38: a *Loader().load([...]) / named-loader
    # load([...]) array (CubeTextureLoader faces) fetches every
    # entry; a manifest widgets template/data pair is fetched
    # for the widget; an archive="a.jar,https://..." list loads
    # every jar (the main pattern only reads an external first
    # entry, so later entries are counted here without
    # double-counting an external first entry).
    for block in re.findall(
            rf"\b\w*Loader\w*{_CALL_GAP}\([^()]*\)\s*\.\s*"
            rf"(?:load|loadAsync){_CALL_GAP}\(\s*\[([^\]]*)\]",
            text):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(
            rf"\b[A-Za-z]\w*[Ll]oader\w*\s*\.\s*"
            rf"(?:load|loadAsync){_CALL_GAP}\(\s*\[([^\]]*)\]",
            text):
        count += len(re.findall(rf"['\"`]\s*{_EXT_URL}", block, re.I))
    for block in re.findall(r'"widgets"\s*:\s*\[([^\]]*)\]',
                            text, re.I):
        count += len(re.findall(
            rf'"(?:template|data)"\s*:\s*"\s*{_EXT_URL}', block, re.I))
    for quoted, bare in re.findall(
            r"\barchive\s*=\s*(?:['\"]([^'\"]*)|([^\s>]+))",
            text, re.I):
        cands = [c.strip() for c in (quoted or bare).split(",")]
        ext = [c for c in cands if re.match(rf"{_EXT_URL}", c, re.I)]
        if ext and not re.match(rf"{_EXT_URL}", cands[0], re.I):
            count += len(ext)
        elif len(ext) > 1:
            count += len(ext) - 1
    # cluster32: an <iframe srcdoc> value is entity-decoded by
    # the HTML parser before the inner document loads, and the
    # standard spelling encodes the markup itself
    # (srcdoc="&lt;img src=&quot;https://...&quot;&gt;") -- the
    # raw scan reads no tag there and measured 0. Count the
    # decoded inner loads beyond what the raw value already
    # counted, so the unencoded spelling is not double-counted.
    for dq, sq in re.findall(
            r"\bsrcdoc\s*=\s*(?:\"([^\"]*)\"|'([^']*)')",
            text, re.I):
        value = dq or sq
        decoded = _html_unescape(value)
        if decoded != value:
            count += max(0, _external_load_count(decoded)
                         - _external_load_count(value))
    # Unquoted srcset (single candidate, no spaces) is valid HTML
    # and measured 0 when only quoted values were scanned (fix21).
    for quoted, bare in re.findall(
            r"\b(?:image)?srcset\s*(?:\|\||&&|\?\?|\+)?=\s*"
            r"(?:['\"]([^'\"]*)|([^\s>]+))",
            text, re.I):
        value = quoted or bare
        count += sum(
            1 for cand in value.split(",")
            if re.match(rf"\s*{_EXT_URL}", cand.strip(), re.I))
    for url in re.findall(
            rf"url\({_CSS_GAP}['\"]?\s*({_EXT_URL}[^)'\"\s]*)",
            text, re.I):
        if not re.search(r"\.(?:woff2?|ttf|otf)(?:[?#]|$)", url, re.I):
            count += 1
    return count

# ---------------------------------------------------------------- budget
def _gz(data: bytes) -> int:
    return len(gzip.compress(data, 9))


def _entry_static_imports(entry_src: str) -> int:
    r"""Count static module pulls in entry.ts (budget gate).

    fix19 counted `^import[\s{*'"]` plus same-line export-from, but
    indented imports and multi-line re-exports
    (`export {\n  x,\n} from "./x"`) still pulled a heavy island
    into the first-screen bundle uncounted, and `import type`
    (erased at build) counted against the budget (cluster22).
    Dynamic import() is the lazy path the budget exists to force
    and does not count.
    """
    count = 0
    lines = entry_src.splitlines()
    for i, line in enumerate(lines):
        stmt = line.strip()
        if not stmt.startswith("import"):
            continue
        rest = stmt[len("import"):]
        # `import/*c*/x from "./heavy"` pulls like the spaced
        # form; cluster29 stripped the comment only for the
        # side-effect string form, the binding form read 0
        # (fix24).
        had_comment = False
        while rest.lstrip().startswith("/*") and "*/" in rest:
            rest = rest.lstrip()
            rest = rest[rest.index("*/") + 2:]
            had_comment = True
        if not rest.strip() or rest.lstrip().startswith("//"):
            # `import\n{x} from "./heavy"` is one static pull
            # split across lines; it measured 0 (cluster25).
            # `import\ntype ...` stays erased, like inline type.
            nxt = next((ln.strip() for ln in lines[i + 1:]
                        if ln.strip()), "")
            if not nxt.startswith(("type ", "type{", "(", ".")):
                count += 1
            continue
        if not had_comment and rest[:1] not in (
                " ", "\t", "{", "*", '"', "'"):
            continue
        rest = rest.strip()
        if rest.startswith(("type ", "type{", "(", ".")):
            continue
        count += 1
    # A second import after ';' on the same line pulls its
    # module too; the per-line scan counted one per line
    # (cluster30). import type after ';' stays erased, and
    # ';\nimport' is the next line, already counted above.
    count += len(re.findall(
        r";[ \t]*import(?:\s|/\*[^*]*\*/)+(?!type[\s{])"
        r"|;[ \t]*import[{'\"*]", entry_src))
    # `export * as ns from "./heavy"` pulls the module exactly like
    # `export * from` but the old pattern required `from` right
    # after `*`, so the namespace re-export measured 0 (cluster23).
    # `export //x\n* from` and a comment between from and the
    # specifier pull like the spaced form but read 0 (fix24).
    count += len(re.findall(
        r"(?:^\s*|;[ \t]*)export" + _CALL_GAP + r"(?!type\b)"
        r"(?:\*(?:(?:\s|/\*[^*]*\*/)+as(?:\s|/\*[^*]*\*/)+\w+)?"
        r"|\{[^}]*\})" + _CALL_GAP + r"from" + _CALL_GAP + r"['\"]",
        entry_src, re.M))
    # cluster48: a block comment or a closing brace before the
    # declaration on the same line (`/*c*/ import x from ...`,
    # `{} import x from ...`, `/*c*/ export * from ...`) pulls
    # exactly like the line-start form, but the per-line scan
    # and the export pattern (line-start or ';' only) read 0.
    # Dynamic import( and import.meta stay uncounted, as does
    # import/export type (erased at build).
    count += len(re.findall(
        r"(?:/\*[^*]*\*/|\})[ \t]*(?:/\*[^*]*\*/[ \t]*)*import"
        r"(?:(?:\s|/\*[^*]*\*/)+(?!type[\s{]|\(|\.)"
        r"|[{\'\"*])",
        entry_src))
    count += len(re.findall(
        r"(?:/\*[^*]*\*/|\})[ \t]*(?:/\*[^*]*\*/[ \t]*)*export"
        + _CALL_GAP + r"(?!type\b)"
        r"(?:\*(?:(?:\s|/\*[^*]*\*/)+as(?:\s|/\*[^*]*\*/)+\w+)?"
        r"|\{[^}]*\})" + _CALL_GAP + r"from" + _CALL_GAP + r"['\"]",
        entry_src))
    # A CJS require() in entry bundles the module exactly like a
    # static import but measured 0 (cluster24). `import x =
    # require(...)` already counted as an import line above.
    # `require\n("./heavy")` split across lines bundles the
    # module exactly like the one-line form but the per-line
    # scan measured 0 (cluster29); scan the joined text with
    # import lines removed.
    # fix27: require?.("./heavy") bundles like require(...).
    joined = "\n".join(
        line for line in entry_src.splitlines()
        if not line.strip().startswith("import")).replace("?.(", "(")
    # require with a line/multiple-block comment gap
    # (require //x\n("./heavy")) pulls like require("./heavy")
    # but read 0 (fix24).
    count += len(re.findall(
        r"\brequire" + _CALL_GAP + r"\(\s*['\"`]", joined))
    # Eager glob/context pulls bundle every matched module into
    # the entry exactly like static imports, but measured 0:
    # import.meta.glob(p, {eager: true}) / globEager (Vite) and
    # require.context(dir, true, re) (webpack, sync by default)
    # hid a whole heavy directory behind one call (cluster43).
    # Lazy glob (no eager) and require.context mode 'lazy' are
    # the lazy path and do not count. cluster46: the deprecated
    # globEagerDefault alias, bracket access
    # (import.meta['glob'], require['context']) and
    # optional-chain calls pull exactly like the dotted forms
    # and measured 0.
    # cluster47: import.meta?.glob / ?.['glob'] and a quoted
    # 'eager' key pull exactly like the dotted/unquoted forms
    # and measured 0. cluster48: a computed ['eager'] key and
    # truthy !!1 / 1 values are the same eager pull.
    for m in re.finditer(
            r"import\.meta(?:(?:\?\.|\.)glob(EagerDefault|Eager)?"
            r"|(?:\?\.)?\[['\"]glob(EagerDefault|Eager)?['\"]\])"
            + _CALL_GAP + r"(?:\?\.)?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        if m.group(1) or m.group(2) or re.search(
                r"(?:(?<![\w$'\"])['\"]?eager['\"]?"
                r"|\[\s*['\"`]eager['\"`]\s*\])"
                r"\s*:\s*(?:true|!0|!!1|1)\b",
                entry_src[m.end():i]):
            count += 1
    for m in re.finditer(
            r"\brequire(?:(?:\?\.|\.)context"
            r"|(?:\?\.)?\[['\"]context['\"]\])"
            + _CALL_GAP + r"(?:\?\.)?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        # 'weak' loads nothing new (like resolveWeak, cluster44);
        # only sync/eager context modes pull into the entry.
        if not re.search(
                r"['\"](?:lazy|weak)['\"]"
                r"|mode\s*:\s*['\"](?:lazy|weak)['\"]",
                entry_src[m.end():i]):
            count += 1
    # Dynamic import() is the lazy path, but the webpack magic
    # comment webpackMode: "eager" bundles the module into the
    # entry chunk with no separate chunk, exactly like a static
    # import, and measured 0 (cluster44). Modes lazy/lazy-once
    # stay lazy chunks and weak pulls nothing new, so only
    # eager counts.
    for m in re.finditer(r"\bimport" + _CALL_GAP + r"\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        if re.search(r"webpackMode\s*:\s*['\"]eager['\"]",
                     entry_src[m.end():i]):
            count += 1
    # require.include() folds the module into the current chunk
    # and require.resolve() bundles it for its id, both entry
    # pulls like require() itself, but measured 0 (cluster44).
    # resolveWeak pulls nothing and stays uncounted.
    count += len(re.findall(
        r"\brequire" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP
        + r"(?:include|resolve)\b"
        + r"|(?:\?\.)?\[['\"](?:include|resolve)['\"]\])"
        + _CALL_GAP + r"(?:\?\.)?\(\s*['\"`]",
        joined))
    # AMD define()/requirejs() dependency arrays load eagerly
    # when the entry module runs, exactly like static imports,
    # but measured 0 (cluster45); count each dependency string
    # in the first array argument. A factory with no array
    # pulls nothing. importScripts() loads synchronously into
    # the worker entry and likewise measured 0; count its
    # string arguments. System.import() is a lazy runtime
    # load and stays uncounted.
    # cluster46: plain AMD require([...], cb) and
    # System.register([...], ...) dependency arrays are the
    # same eager pull define/requirejs counted in cluster45,
    # and optional-chain calls (define?.([...])) pull like
    # the plain form; all measured 0. require.ensure stays
    # an async chunk and does not match (no bare paren).
    # cluster47: System?.register / System['register'] and
    # bracket-global window['define'] / ['requirejs'] deps
    # arrays are the same eager pull and measured 0.
    for m in re.finditer(
            r"\b(?:define|requirejs|require"
            r"|System(?:(?:\?\.|\.)register"
            r"|(?:\?\.)?\[['\"]register['\"]\])"
            r"|\[['\"](?:define|requirejs)['\"]\])"
            + _CALL_GAP + r"(?:\?\.)?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        args = entry_src[m.end():i - 1]
        bracket = args.find("[")
        if bracket < 0 or "=>" in args[:bracket] or re.search(
                r"\bfunction\b", args[:bracket]):
            continue
        depth, j = 1, bracket + 1
        while j < len(args) and depth:
            depth += {"[": 1, "]": -1}.get(args[j], 0)
            j += 1
        count += len(re.findall(
            r"['\"`][^'\"`]*['\"`]", args[bracket:j]))
    # cluster47: globalThis['importScripts'] / ?.['importScripts']
    # load synchronously like the bare form and measured 0.
    for m in re.finditer(
            r"(?:\bimportScripts|\[['\"]importScripts['\"]\])"
            + _CALL_GAP + r"(?:\?\.)?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        count += len(re.findall(
            r"['\"`][^'\"`]*['\"`]", entry_src[m.end():i - 1]))
    return count


def measure_budget(root: Path = ROOT) -> dict:
    """实测全部预算项；缺文件/缺标记抛 ValueError（fail-closed）。"""
    index = root / "ui2-clean/index.html"
    if not index.exists():
        raise ValueError(f"首屏文件缺失: {index}")
    raw = index.read_bytes()
    html = raw.decode("utf-8", "replace")
    # cluster41: reversed markers measured bundle=0 (the slice
    # is empty) and duplicated markers hid a second bundle in
    # the author source; either shape defeats the bundle cap
    # while the gate stays green. Exactly one ordered pair.
    if html.count(ISLANDS_START) != 1 or html.count(ISLANDS_END) != 1:
        raise ValueError("islands bundle 注入标记须恰一对（fail-closed）")
    a = html.index(ISLANDS_START)
    b = html.index(ISLANDS_END)
    if b < a:
        raise ValueError("islands bundle 注入标记顺序颠倒（fail-closed）")
    bundle = html[a:b].encode()
    author = (html[:a] + html[b:]).encode()
    # Every data:image URI counts, not only lowercase ;base64, ones:
    # shipped index already carries 2 url("data:image/svg+xml,...")
    # chevrons the old regex never counted, and params/uppercase
    # forms (data:image/png;charset=utf-8;base64,, DATA:IMAGE/...)
    # measured 0 too (fix19).
    inline_sizes = []
    for m in re.finditer(
            r"data:image/[\w.+-]+(?:;[^,]*?)?;base64,([A-Za-z0-9+/=]+)"
            r"|data:image/[\w.+-]+(?:;[^,]*)?,([^\"\`<\n]+)",
            html, re.I):
        if m.group(1) is not None:
            inline_sizes.append(
                len(base64.b64decode(m.group(1), validate=False)))
        else:
            payload = m.group(2).strip().rstrip(")")
            inline_sizes.append(len(unquote_to_bytes(payload)))
    entry = root / "frontend/src/workbench/entry.ts"
    if not entry.exists():
        raise ValueError(f"entry 缺失: {entry}")
    entry_src = entry.read_text(encoding="utf-8")
    # 真懒 chunk 由各 vite config 出货到 ui2-clean/assets/*.js；
    # 旧口径量构建中间目录 dist-islands（仓内不存在）恒为 0，
    # 预算从未真拦（frontend-gates-fix13）。缺失/空 fail-closed。
    assets = root / "ui2-clean/assets"
    # Every shipped asset file is measured, recursively: JS lazy
    # chunks and non-JS payloads (living3d .glb, monaco .css/.ttf,
    # world.json) alike. Sizing only top-level *.js left 2.53MB of
    # shipped non-JS assets outside the gate (cluster19).
    shipped = [p for p in sorted(assets.rglob("*")) if p.is_file()] \
        if assets.is_dir() else []
    # cluster41: .mjs/.cjs (and .JS) chunks classified as non-JS
    # payload, escaping the lazy-chunk caps their .js twins obey.
    js_suffixes = {".js", ".mjs", ".cjs"}
    lazy_sizes = [p.stat().st_size for p in shipped
                  if p.suffix.lower() in js_suffixes]
    non_js_sizes = [p.stat().st_size for p in shipped
                    if p.suffix.lower() not in js_suffixes]
    if not lazy_sizes:
        raise ValueError(f"出货懒 chunk 缺失: {assets}（fail-closed）")
    icons = {}
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        p = root / "ui2-clean/icons" / name
        if not p.exists():
            raise ValueError(f"PWA 图标缺失: {p}")
        icons[name] = p.stat().st_size
    # ui2-workbench-only shipped payload: sw.js + rig/** (mascot rig
    # assets) ship with the package (test_packaging_ui2_workbench)
    # but were outside every budget key -- 3.61MB of rig assets could
    # grow without limit while the gate stayed green (cluster20).
    # Missing/empty fail-closed, same as icons/lazy chunks.
    sw = root / "ui2-workbench/sw.js"
    rig_dir = root / "ui2-workbench/rig"
    if not sw.exists() or not rig_dir.is_dir():
        raise ValueError(f"出货 sw.js/rig 缺失: {sw} {rig_dir}（fail-closed）")
    rig_sizes = [p.stat().st_size
                 for p in sorted(rig_dir.rglob("*")) if p.is_file()]
    if not rig_sizes:
        raise ValueError(f"出货 rig 资产为空: {rig_dir}（fail-closed）")
    # External refs and @font-face were counted in index.html only:
    # the shipped lazy assets (~15MB JS/CSS) were never scanned, so
    # an island could load a CDN script/style/font -- or add local
    # @font-face faces (7 already ship in monaco/calendar/rich-text
    # chunks) -- while every external/font budget read 0 against a
    # 0 budget (cluster21). Scan shipped text assets + sw.js too.
    # data:font is excluded here: file-preview builds that URI at
    # runtime from the user's own file, it is not a shipped font.
    asset_font_faces = 0
    asset_external_fonts = 0
    asset_external_refs = 0
    # cluster41: the scan set missed whole shipped surfaces --
    # .mjs/.cjs/.webmanifest assets, the ui2-workbench runtime
    # twin (index.html + assets/, byte-identical today but a
    # drifted external ref there ships to Hughes uncounted),
    # rig text (rig-engine.js/segment.py/README), and the
    # ui2-clean root *.inline.js inlined into index. Each
    # measured 0 against the 0 budget. Mirror/rig surfaces are
    # external/font-ref scanned only: @font-face counting
    # stays on the clean tree so the mirror does not double
    # the exact-locked 7. A missing manifest was silently
    # skipped; both trees ship one, so missing is fail-closed
    # like icons/sw/rig above.
    # cluster42: .htm/.yaml/.toml/.ini/.sh shipped text and
    # extensionless files (config, _redirects) were sized as
    # non-JS payload but never external-scanned.
    text_suffixes = {".js", ".mjs", ".cjs", ".mts", ".cts", ".jsx",
                     ".tsx", ".css", ".html", ".htm", ".xhtml",
                     ".json", ".txt", ".svg", ".xml", ".webmanifest",
                     ".md", ".py", ".yaml", ".yml", ".toml", ".ini",
                     ".cfg", ".conf", ".properties", ".sh", ".bat",
                     ".ps1"}

    def _is_text(p):
        return p.suffix.lower() in text_suffixes \
            or p.suffix == "" or p.name.startswith("LICENSE")

    def _scan_external(p):
        nonlocal asset_external_fonts, asset_external_refs
        text = p.read_bytes().decode("utf-8", "replace")
        asset_external_fonts += len(re.findall(
            rf"url\({_CSS_GAP}['\"]?\s*{_EXT_URL}[^)]*\.(?:woff2?|ttf|otf)",
            text, re.I))
        asset_external_refs += _external_load_count(text)

    for p in [*shipped, sw]:
        if not _is_text(p):
            continue
        text = p.read_bytes().decode("utf-8", "replace")
        asset_font_faces += len(re.findall(r"@font-face", text, re.I))
        asset_external_fonts += len(re.findall(
            rf"url\({_CSS_GAP}['\"]?\s*{_EXT_URL}[^)]*\.(?:woff2?|ttf|otf)",
            text, re.I))
        asset_external_refs += _external_load_count(text)
    # cluster26: the PWA manifests sit at the tree roots, outside
    # assets/, so their icon srcs were never scanned; an external
    # icon URL measured 0 against the 0 budget.
    manifest_sizes = []
    for manifest in (root / "ui2-clean/manifest.webmanifest",
                     root / "ui2-workbench/manifest.webmanifest"):
        if not manifest.exists():
            raise ValueError(f"PWA manifest 缺失: {manifest}（fail-closed）")
        _scan_external(manifest)
        # cluster43: manifests were external-scanned but never
        # sized; a multi-MB manifest (huge icons/description)
        # shipped outside every budget key.
        manifest_sizes.append(manifest.stat().st_size)
    workbench_index = root / "ui2-workbench/index.html"
    if not workbench_index.exists():
        raise ValueError(f"运行时孪生 index 缺失: {workbench_index}（fail-closed）")
    _scan_external(workbench_index)
    for p in sorted((root / "ui2-clean").glob("*.js")):
        _scan_external(p)
    # cluster42: the whole ui2-workbench tree is copied into
    # the bundle (build_cloud_bundle _copy_tree), but only
    # assets/+rig/ were scanned and only sw/rig sized: a root
    # extra.html, icons/icon-1024.png or a new media/ subdir
    # shipped unmeasured and unscanned. Scan every remaining
    # text file in the tree once (sw/manifest/index already
    # scanned above) and size the rest under its own budget.
    workbench = root / "ui2-workbench"
    already_scanned = {sw, workbench_index,
                       workbench / "manifest.webmanifest"}
    other_sizes = []
    for p in sorted(workbench.rglob("*")):
        if not p.is_file():
            continue
        if p not in already_scanned and _is_text(p):
            _scan_external(p)
        rel = p.relative_to(workbench)
        if rel.parts[0] in ("assets", "rig") or p in already_scanned:
            continue
        other_sizes.append(p.stat().st_size)
    # HTML tag/attribute names and the lazy keyword are
    # case-insensitive and allow spaces around '=': <IMG> measured
    # 0 non-lazy and loading = "lazy" measured non-lazy (fix19).
    img_tags = re.findall(r"<img\b[^>]*>", html, re.I)
    non_lazy_img = sum(
        1 for t in img_tags
        if not re.search(r"loading\s*=\s*['\"]?\s*lazy\b", t, re.I))
    return {
        "first_screen_html_raw_bytes": len(raw),
        "first_screen_html_gzip_bytes": _gz(raw),
        "islands_bundle_raw_bytes": len(bundle),
        "islands_bundle_gzip_bytes": _gz(bundle),
        "author_source_raw_bytes": len(author),
        "inline_images_total_decoded_bytes": sum(inline_sizes),
        "inline_image_max_decoded_bytes": max(inline_sizes, default=0),
        "inline_images_max_count": len(inline_sizes),
        "font_face_max_count": len(re.findall(r"@font-face", html, re.I)),
        # External means https://, http:// AND protocol-relative //:
        # counting only src="https://..." let //cdn, src = "...",
        # unquoted src and CSS @import ship external deps at a
        # measured 0 against a 0 budget (fix18).
        # Browsers trim leading whitespace in attribute values and
        # decode entities before loading, so src=" https://..." and
        # src="&#47;&#47;cdn" are external too (fix19).
        "external_font_refs_max": len(re.findall(
            r"data:(?:font|application/font)"
            rf"|url\({_CSS_GAP}['\"]?\s*{_EXT_URL}[^)]*\.(?:woff2?|ttf|otf)",
            html, re.I)) + asset_external_fonts,
        "external_script_or_style_refs_max":
            _external_load_count(html) + asset_external_refs,
        "shipped_asset_font_face_max_count": asset_font_faces,
        "icon_192_max_bytes": icons["icon-192.png"],
        "icon_512_max_bytes": icons["icon-512.png"],
        "icon_512_maskable_max_bytes": icons["icon-512-maskable.png"],
        "shipped_non_js_asset_max_raw_bytes": max(non_js_sizes, default=0),
        "shipped_non_js_assets_total_max_raw_bytes": sum(non_js_sizes),
        "entry_static_imports_max": _entry_static_imports(entry_src),
        "lazy_chunk_max_raw_bytes": max(lazy_sizes, default=0),
        "lazy_chunks_total_max_raw_bytes": sum(lazy_sizes),
        "non_lazy_img_max": non_lazy_img,
        "workbench_sw_max_bytes": sw.stat().st_size,
        "manifest_max_bytes": max(manifest_sizes),
        "workbench_rig_asset_max_raw_bytes": max(rig_sizes),
        "workbench_rig_assets_total_max_raw_bytes": sum(rig_sizes),
        "workbench_other_asset_max_raw_bytes": max(other_sizes, default=0),
        "workbench_other_assets_total_max_raw_bytes": sum(other_sizes),
        "_lazy_chunk_count": len(lazy_sizes),
        "_non_js_asset_count": len(non_js_sizes),
        "_rig_file_count": len(rig_sizes),
        "_workbench_other_file_count": len(other_sizes),
    }


def validate_budget(budget) -> list[str]:
    """预算值只能是登记过的非负整数上限（fail-closed）。

    perf-budget.json 是仓内文件，Python json 还认 NaN/Infinity：
    NaN 上限时 value > limit 恒 False，打印 FAIL 却不进 failures，
    门照样 PASS；Infinity 恒过；字符串上限直接 TypeError 崩门。
    调预算须登记原因的 $comment 此前也无人核，删掉照样绿。
    """
    if not isinstance(budget, dict):
        return ["perf-budget 不是对象（fail-closed）"]
    failures = []
    comment = budget.get("$comment")
    if not (isinstance(comment, str) and comment.strip()):
        failures.append("$comment 缺失/为空（调预算须登记原因，fail-closed）")
    for key, limit in budget.items():
        if key.startswith("$"):
            if key != "$comment":
                failures.append(f"{key}: 未知 $ 登记键（fail-closed，禁止藏预算）")
            continue
        if type(limit) is not int or limit < 0:
            failures.append(f"{key}: 预算上限 {limit!r} 须为非负整数"
                            "（NaN/Infinity/浮点/字符串禁止放宽预算门）")
    return failures


def check_budget(root: Path = ROOT, budget: dict | None = None) -> list[str]:
    if budget is None:
        budget = json.loads((root / "frontend/gates/perf-budget.json")
                            .read_text(encoding="utf-8"))
    measured = measure_budget(root)
    failures = validate_budget(budget)
    if not isinstance(budget, dict):
        return failures
    for key, limit in budget.items():
        if key.startswith("$") or type(limit) is not int or limit < 0:
            continue
        if key not in measured:
            failures.append(f"{key}: 预算项无实测口径（fail-closed，禁止无口径预算）")
            continue
        value = measured[key]
        status = "OK " if value <= limit else "FAIL"
        print(f"[{status}] {key}: 实测 {value} / 预算 {limit}")
        if value > limit:
            failures.append(f"{key} 超预算: {value} > {limit}")
    for key in measured:
        if not key.startswith("_") and key not in budget:
            failures.append(f"{key}: 实测项无预算上限（fail-closed，禁止删预算键绕过）")
    print(f"懒加载分片: {measured['_lazy_chunk_count']} 个"
          f"（出货 ui2-clean/assets/*.js；新重 island 须动态 import "
          f"分片或登记调预算）")
    return failures


def cmd_budget(_args) -> int:
    try:
        failures = check_budget()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"性能预算门 FAIL（fail-closed）: {exc}")
        return 1
    if failures:
        print("性能预算门 FAIL，阻断合并:")
        for f in failures:
            print(" -", f)
        return 1
    print("性能预算门 PASS")
    return 0


# ---------------------------------------------------------------- visual
def diff_pair(base_path, new_path, delta):
    """像素对比（承 docs/visual-baseline-diff.py 口径，唯一实现在此）。

    返回 (变化像素占比, 平均绝对差, 尺寸是否一致)。"""
    from PIL import Image, ImageChops
    a = Image.open(base_path).convert("RGB")
    b = Image.open(new_path).convert("RGB")
    if a.size != b.size:
        return None, None, False
    diff = ImageChops.difference(a, b)
    lut = [0] * (delta + 1) + [255] * (255 - delta)
    mask = None
    for ch in diff.split():
        binary = ch.point(lut)
        mask = binary if mask is None else ImageChops.lighter(mask, binary)
    hist = mask.histogram()
    changed = hist[255] if len(hist) > 255 else 0
    total = a.size[0] * a.size[1]
    ratio = changed / total if total else 0.0
    dhist = diff.histogram()
    ssum = sum(v * dhist[band * 256 + v] for band in range(3) for v in range(256))
    mean_abs = ssum / (total * 3) if total else 0.0
    return ratio, mean_abs, True


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        raise ValueError(f"视觉基线 manifest 缺失: {MANIFEST_PATH}（fail-closed）")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def verify_baseline_registered(manifest: dict) -> list[str]:
    """基线文件哈希必须与 manifest 登记一致，未登记改动 FAIL。"""
    failures = []
    registered = manifest.get("files", {})
    on_disk = {p.name for p in BASELINE_DIR.glob("*.png")}
    for name in sorted(set(registered) | on_disk):
        if name not in registered:
            failures.append(f"{name}: 基线文件未登记（须 --update-baseline --reason 登记）")
            continue
        path = BASELINE_DIR / name
        if not path.exists():
            failures.append(f"{name}: 已登记基线文件缺失")
            continue
        with open(path, "rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        if digest != registered[name]:
            failures.append(f"{name}: 基线哈希与登记不一致（未登记改动，阻断）")
    return failures


def capture_scenes(manifest: dict, out_dir: Path) -> list[str]:
    """Playwright 双端截图；pageerror 即失败。返回失败清单。"""
    from playwright.sync_api import sync_playwright
    out_dir.mkdir(parents=True, exist_ok=True)
    url = INDEX_HTML.resolve().as_uri()
    failures = []
    launch_kw = {"args": ["--no-sandbox", "--no-crashpad"]}
    binary = os.environ.get("JARVIS_BROWSER_BINARY")
    if binary:
        launch_kw["executable_path"] = binary
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**launch_kw)
        for scene in manifest["scenes"]:
            page = browser.new_page(
                viewport={"width": scene["width"], "height": scene["height"]},
                reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_timeout(1200)
            click_text = scene.get("click_text")
            if click_text:
                clicked = page.evaluate(
                    """(txt) => { const els=[...document.querySelectorAll(
                        'button,a,[role=button]')].filter(e =>
                        e.offsetParent !== null &&
                        (e.innerText||'').includes(txt));
                      if (!els.length) return false; els[0].click(); return true; }""",
                    click_text)
                if not clicked:
                    failures.append(f"{scene['name']}: 未找到含「{click_text}」的可点元素")
                # 弹窗入场/聚焦滚动须定格再拍（手机创建实测 800ms 时底部
                # 吉祥物行位置漂移，变化占比 0.0078 假阳性）。
                page.wait_for_timeout(2200)
            page.screenshot(path=str(out_dir / f"{scene['name']}.png"),
                            animations="disabled")
            if errors:
                failures.append(f"{scene['name']}: pageerror {errors[:3]}")
            page.close()
        browser.close()
    return failures


REQUIRED_SCENES = {
    "desktop1440-empty": (1440, 900, None),
    "desktop1440-create": (1440, 900, "创建"),
    "mobile390-empty": (390, 844, None),
    "mobile390-create": (390, 844, "创建"),
}


def validate_manifest(manifest: dict) -> list[str]:
    """视觉门参数/覆盖只能收紧不能放宽（fail-closed）。

    manifest 是仓内文件：threshold 调大、delta 调大（255 时黑白差
    占比恒 0）、删场景/删 click_text 都能让门静默变绿。口径承
    docs/visual-baseline-20261219.md §7：threshold<=0.001、delta<=8、
    双端空态+创建四场景必在；额外场景可加，必备场景不可删改。
    """
    if not isinstance(manifest, dict):
        return ["manifest 不是对象（fail-closed）"]
    failures = []
    threshold = manifest.get("threshold", 0.001)
    if type(threshold) not in (int, float) or not 0 < threshold <= 0.001:
        failures.append(f"threshold {threshold!r} 超出 (0, 0.001]（禁止放宽视觉门）")
    delta = manifest.get("delta", 8)
    if type(delta) is not int or not 0 <= delta <= 8:
        failures.append(f"delta {delta!r} 超出 [0, 8]（禁止放宽视觉门）")
    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return failures + ["scenes 缺失/为空（fail-closed）"]
    by_name = {}
    for scene in scenes:
        if not isinstance(scene, dict) or not isinstance(scene.get("name"), str):
            failures.append(f"场景条目无效: {scene!r}")
            continue
        name = scene["name"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
            # Scene names become screenshot/baseline file paths;
            # ../../evil would write outside the baseline dir.
            failures.append(f"{name}: 场景名须为安全文件名（禁止路径穿越）")
        if name in by_name:
            failures.append(f"{name}: 场景重名（截图互相覆盖）")
        by_name[name] = scene
        if type(scene.get("width")) is not int or scene["width"] <= 0 \
                or type(scene.get("height")) is not int or scene["height"] <= 0:
            failures.append(f"{name}: width/height 须为正整数")
        click = scene.get("click_text")
        if click is not None and not (isinstance(click, str) and click):
            failures.append(f"{name}: click_text 须为非空字符串")
    for name, (width, height, click) in REQUIRED_SCENES.items():
        scene = by_name.get(name)
        if scene is None:
            failures.append(f"{name}: 必备场景缺失（禁止删场景降覆盖）")
        elif (scene.get("width"), scene.get("height"),
              scene.get("click_text")) != (width, height, click):
            failures.append(f"{name}: 必备场景尺寸/click_text 被改（禁止降覆盖）")
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != {
            f"{name}.png" for name in by_name}:
        failures.append("files 登记与 scenes 不一致（fail-closed）")
    return failures


def compare_to_baseline(manifest: dict, shots_dir: Path) -> list[str]:
    threshold = manifest.get("threshold", 0.001)
    delta = manifest.get("delta", 8)
    failures = validate_manifest(manifest)
    expected = {f"{s['name']}.png" for s in manifest["scenes"]}
    actual = {p.name for p in shots_dir.glob("*.png")}
    for name in sorted(expected | actual):
        if name not in actual:
            failures.append(f"{name}: 截图缺失")
            continue
        if name not in expected:
            failures.append(f"{name}: 多余截图（基线无此场景）")
            continue
        ratio, mean_abs, same = diff_pair(BASELINE_DIR / name, shots_dir / name, delta)
        if not same:
            failures.append(f"{name}: 尺寸与基线不一致")
            continue
        verdict = "PASS" if ratio <= threshold else "FAIL 新增视觉差异"
        print(f"[{verdict}] {name}: 变化占比 {ratio:.6f} 平均差 {mean_abs:.3f}"
              f"（阈值 {threshold}）")
        if ratio > threshold:
            failures.append(
                f"{name}: 变化占比 {ratio:.6f} > {threshold}，阻断合并；"
                "确属批准的形态变更须 --update-baseline --reason 登记更新")
    return failures


def update_baseline(manifest: dict, reason: str) -> int:
    # REGISTER.md is the audit trail: a whitespace-only reason
    # registers nothing, and a newline in --reason forges extra
    # register entries. Reject before capturing (fix19).
    if not isinstance(reason, str) or not reason.strip() \
            or any(ord(c) < 32 or ord(c) == 127 for c in reason):
        print("拒绝更新基线：--reason 须为非空单行登记原因（fail-closed）")
        return 2
    reason = reason.strip()
    failures = capture_scenes(manifest, BASELINE_DIR)
    if failures:
        print("基线更新 FAIL（截图失败，不登记）:")
        for f in failures:
            print(" -", f)
        return 1
    files = {}
    for scene in manifest["scenes"]:
        name = f"{scene['name']}.png"
        with open(BASELINE_DIR / name, "rb") as handle:
            files[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    manifest["files"] = files
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except OSError:
        head = "unknown"
    today = datetime.date.today().isoformat()
    entry = (f"- {today} HEAD {head} 原因：{reason}；文件："
             + ", ".join(f"{n} sha256:{h[:12]}" for n, h in sorted(files.items())) + "\n")
    if not REGISTER_PATH.exists():
        REGISTER_PATH.write_text(
            "# 视觉基线更新登记\n\n基线只能经 "
            "`python3 scripts/frontend_gates.py visual --update-baseline --reason <原因>` "
            "更新并在此登记；未登记改动被门阻断。\n\n", encoding="utf-8")
    with REGISTER_PATH.open("a", encoding="utf-8") as fh:
        fh.write(entry)
    print("基线已更新并登记:", entry.strip())
    return 0


def cmd_visual(args) -> int:
    try:
        manifest = load_manifest()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"视觉回归门 FAIL（fail-closed）: {exc}")
        return 1
    failures = validate_manifest(manifest)
    if failures:
        print("视觉回归门 FAIL（manifest 参数/覆盖核查）:")
        for f in failures:
            print(" -", f)
        return 1
    if args.update_baseline:
        if not args.reason:
            print("拒绝更新基线：必须 --reason 登记原因（显式登记，fail-closed）")
            return 2
        return update_baseline(manifest, args.reason)
    failures = verify_baseline_registered(manifest)
    if failures:
        print("视觉回归门 FAIL（基线登记核查）:")
        for f in failures:
            print(" -", f)
        return 1
    shots_dir = Path(args.shots_dir) if args.shots_dir else Path(
        tempfile.mkdtemp(prefix="jarvis-visual-gate-"))
    failures = capture_scenes(manifest, shots_dir)
    failures += compare_to_baseline(manifest, shots_dir)
    print(f"截图目录: {shots_dir}")
    if failures:
        print("视觉回归门 FAIL，阻断合并:")
        for f in failures:
            print(" -", f)
        return 1
    print("视觉回归门 PASS")
    return 0


def cmd_self_test(_args) -> int:
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "base.png"
        Image.new("RGB", (64, 64), (200, 200, 200)).save(base)
        ratio, mean_abs, same = diff_pair(base, base, 8)
        ok = same and ratio == 0.0 and mean_abs == 0.0
        img = Image.open(base).convert("RGB")
        for y in range(32):
            for x in range(32):
                img.putpixel((x, y), (0, 0, 0))
        perturbed = Path(td) / "perturbed.png"
        img.save(perturbed)
        ratio2, _m, same2 = diff_pair(base, perturbed, 8)
        ok = ok and same2 and ratio2 > 0.001
        print(f"同图 diff={ratio} 扰动 diff={ratio2:.6f}")
    print("SELF-TEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="JARVIS 前端常驻门（性能预算+视觉回归）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("budget", help="性能预算门")
    vis = sub.add_parser("visual", help="视觉回归常驻门")
    vis.add_argument("--shots-dir", help="截图输出目录（默认临时目录）")
    vis.add_argument("--update-baseline", action="store_true",
                     help="更新基线（必须同时 --reason 登记）")
    vis.add_argument("--reason", help="基线更新原因（登记入 REGISTER.md）")
    sub.add_parser("self-test", help="像素对比自测")
    args = ap.parse_args()
    return {"budget": cmd_budget, "visual": cmd_visual,
            "self-test": cmd_self_test}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
