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
    # cluster49: a BOM before the first declaration is stripped
    # by bundlers, so the import still pulls; it read 0.
    entry_src = entry_src.lstrip("\ufeff")
    # cluster55: a unicode-escaped identifier (requ\\u0069re,
    # def\\u0069ne, System.reg\\u0069ster, Reflect.\\u0061pply,
    # {eag\\u0065r: true}) is the same name to the JS engine
    # and pulls exactly like the plain spelling, but every
    # pattern below knew only the plain form and all read 0.
    # Normalise escapes that decode to a known pull name once,
    # like the cluster54 bracket-key normalisation. import.meta
    # itself must not contain escapes (SyntaxError), so meta is
    # not a pull name here.
    _pull_names = {
        "require", "define", "requirejs", "importScripts",
        "createRequire", "System", "Reflect", "Function",
        "__webpack_require__",
        "context", "include", "resolve", "register", "glob",
        "globEager", "globEagerDefault", "call", "apply",
        "bind", "construct", "prototype", "eager",
        "ensure", "resolveWeak",
    }

    def _unescape_ident(m):
        token = m.group(0)
        try:
            decoded = re.sub(
                r"\\u(?:\{([0-9a-fA-F]+)\}|([0-9a-fA-F]{4}))",
                lambda u: chr(int(u.group(1) or u.group(2), 16)),
                token)
        except (ValueError, OverflowError):
            return token
        return decoded if decoded in _pull_names else token

    entry_src = re.sub(
        r"(?:[A-Za-z_$][\w$]*)?"
        r"(?:\\u(?:\{[0-9a-fA-F]+\}|[0-9a-fA-F]{4})[\w$]*)+",
        _unescape_ident, entry_src)
    # cluster62: a quoted key carrying a hex escape
    # (window['\\x72equire'], require['\\x63ontext'],
    # {'eag\\x65r': true}) and a concatenated bracket key
    # (window['req' + 'uire'], require['con' + 'text'],
    # {['eag' + 'er']: true}) are the same member access /
    # computed key as the tight form, but every pattern below
    # knew only the literal name (cluster55 unescaped bare
    # identifiers, which incidentally covered \\u inside
    # quotes, never \\x) and all read 0. Normalise a quoted
    # string that decodes exactly to a known pull name, and a
    # bracket concatenation of quoted parts that joins to one,
    # once, like the cluster54 normalisation. A concatenation
    # with a variable part is not a known key and stays.
    def _decode_quoted(body):
        try:
            return re.sub(
                r"\\(?:x([0-9a-fA-F]{2})"
                r"|u(?:\{([0-9a-fA-F]+)\}|([0-9a-fA-F]{4}))"
                r"|([0-7]{1,3}))",
                lambda u: chr(int(u.group(1) or u.group(2)
                                  or u.group(3), 16))
                if u.group(4) is None
                else chr(int(u.group(4), 8)), body)
        except (ValueError, OverflowError):
            return body

    def _quoted_key(m):
        decoded = _decode_quoted(m.group(2))
        return "'" + decoded + "'" if decoded in _pull_names \
            else m.group(0)

    entry_src = re.sub(
        r"(['\"`])((?:\\.|(?!\1)[^\\\n])*)\1",
        _quoted_key, entry_src)
    _part = r"['\"`][^'\"`\n]*['\"`]"

    def _concat_key(m):
        parts = re.findall(_part, m.group(1))
        joined = "".join(_decode_quoted(part[1:-1])
                         for part in parts)
        return "['" + joined + "']" if joined in _pull_names \
            else m.group(0)

    entry_src = re.sub(
        r"\[\s*\(?(" + _CALL_GAP + _part
        + r"(?:\s*\+" + _CALL_GAP + _part + r")+"
        + _CALL_GAP + r")\)?\s*\]", _concat_key, entry_src)
    # cluster63: a key built at runtime from literals --
    # template interpolation (window[`req${'uire'}`]),
    # ['req','uire'].join(''), 'req'.concat('uire'),
    # String.fromCharCode(...), String.raw`require`, and an
    # octal-escaped quoted key (window['\162equire'], decoded
    # above) -- is the same member access as the tight form,
    # but every pattern below knew only the literal name and
    # all read 0. Normalise only when the built key is
    # exactly a known pull name; a variable part stays.
    def _built_key(joined):
        return "['" + joined + "']" if joined in _pull_names \
            else None

    def _join_key(m):
        parts = [_decode_quoted(part[1:-1])
                 for part in re.findall(_part, m.group(1))]
        return _built_key(_decode_quoted(m.group(3)).join(parts)) \
            or m.group(0)

    entry_src = re.sub(
        r"\[\s*\[((?:\s*" + _part + r"\s*,?)+)\]\s*\.\s*join"
        r"\s*\(\s*(['\"`])((?:\\.|(?!\2)[^\\\n])*)\2\s*\)\s*\]",
        _join_key, entry_src)

    def _concat_method_key(m):
        parts = [_decode_quoted(part[1:-1])
                 for part in re.findall(_part, m.group(3))]
        if re.sub(_part + r"|\s|,", "", m.group(3)):
            return m.group(0)
        return _built_key(_decode_quoted(m.group(2))
                          + "".join(parts)) or m.group(0)

    entry_src = re.sub(
        r"\[\s*(['\"`])((?:\\.|(?!\1)[^\\\n])*)\1\s*\.\s*concat"
        r"\s*\(([^()]*)\)\s*\]", _concat_method_key, entry_src)

    def _char_code_key(m):
        try:
            joined = "".join(chr(int(n)) for n in
                             re.findall(r"\d+", m.group(1)))
        except (ValueError, OverflowError):
            return m.group(0)
        return _built_key(joined) or m.group(0)

    entry_src = re.sub(
        r"\[\s*String\s*\.\s*from(?:CharCode|CodePoint)\s*"
        r"\(([\d\s,]+)\)\s*\]", _char_code_key, entry_src)
    entry_src = re.sub(
        r"\[\s*String\s*\.\s*raw\s*['\"`]([^'\"`]+)['\"`]\s*\]",
        lambda m: _built_key(m.group(1)) or m.group(0), entry_src)

    def _template_key(m):
        body, out, i = m.group(1), "", 0
        for seg in re.finditer(r"\$\{([^}]*)\}", body):
            out += body[i:seg.start()]
            inner = seg.group(1).strip()
            if not re.fullmatch(_part, inner):
                return m.group(0)
            out += _decode_quoted(inner[1:-1])
            i = seg.end()
        return _built_key(out + body[i:]) or m.group(0)

    entry_src = re.sub(
        r"\[\s*`((?:[^`$]|\$(?!\{)|\$\{[^}]*\})*)`\s*\]",
        _template_key, entry_src)
    # cluster54: bracket-access key spelling -- a template
    # literal key (window[`require`], require[`context`],
    # import.meta[`glob`], System[`register`], require[`call`],
    # Reflect[`apply`], Function[`prototype`]) and whitespace/
    # comment gaps inside the brackets (window[ 'require' ],
    # require[/*c*/'context']) are the same member access as
    # the tight quoted form, but every bracket pattern below
    # only knew ['...'] and all of them read 0. Normalise the
    # known pull key names to the tight form once, like the
    # cluster52 ?. normalisation; resolveWeak/ensure are not
    # pull keys and stay unnormalised (still uncounted).
    entry_src = re.sub(
        r"\[" + _CALL_GAP + r"['\"`]"
        r"(require|define|requirejs|importScripts|Reflect|register"
        r"|createRequire|__webpack_require__"
        r"|context|include|resolve|glob(?:EagerDefault|Eager)?"
        r"|call|apply|bind|construct|prototype)['\"`]"
        + _CALL_GAP + r"\]",
        r"['\1']", entry_src)
    # cluster64: a pull callee extracted rather than named --
    # Reflect.get(window, 'require')('./x'),
    # Object.values({r: require})[0]('./x'),
    # Object.entries/assign/fromEntries/freeze and spread
    # copies, Object.getOwnPropertyDescriptor(...).value,
    # new Map([['r', require]]).get('r')('./x'),
    # new Set([require]).values().next().value('./x') --
    # pulls exactly like the bare callee, but no pattern knew
    # a callee behind an extraction and all read 0 (the
    # Object.values/Map.get forms were cluster63's recorded
    # exclusions). A key built by a literal string transform
    # (window[atob('cmVxdWlyZQ==')], window[decodeURIComponent
    # ('%72equire')], 'eriuqer'.split('').reverse().join(''),
    # 'xrequire'.slice(1), 'REQUIRE'.toLowerCase(), trim/
    # replace/substring forms) is the same member access and
    # read 0. And bind-then-call (require.bind(null)('./x'),
    # define.bind(null)([...]), import.meta.glob.bind(null)
    # (..., {eager: true}), Function.prototype.bind.call
    # (require, null)('./x')) read 0 -- while
    # require.context.bind(null)('./d', 'lazy') false-counted
    # through the indirect loop, whose rest was empty.
    # Normalise each extraction/transform/bind spelling to
    # the tight callee form once, like the cluster54-63
    # normalisations; lazy context, non-eager glob, a wrong
    # Map/object key and a bare bind stay uncounted through
    # the loops below. Alias assignment (const r = require,
    # destructuring) stays a recorded exclusion.
    _callee_expr = (
        r"(?:import" + _CALL_GAP + r"\." + _CALL_GAP + r"meta"
        + _CALL_GAP + r"(?:\." + _CALL_GAP
        + r"glob(?:EagerDefault|Eager)?"
        + r"|\[['\"]glob(?:EagerDefault|Eager)?['\"]\])"
        + r"|[\w$]+(?:" + _CALL_GAP + r"(?:\." + _CALL_GAP
        + r"[\w$]+|\[['\"][^'\"]+['\"]\]))*"
        + r"(?:\([^()]*\))?)")
    _obj_expr = (
        r"(?:import" + _CALL_GAP + r"\." + _CALL_GAP + r"meta"
        + r"|[\w$]+(?:" + _CALL_GAP + r"(?:\." + _CALL_GAP
        + r"[\w$]+|\[['\"][^'\"]+['\"]\]))*)")

    def _transform_key(m):
        fn, body = m.group(1), _decode_quoted(m.group(3))
        try:
            if fn == "atob":
                pad = "=" * (-len(body) % 4)
                value = base64.b64decode(body + pad).decode()
            elif fn == "unescape":
                value = re.sub(
                    r"%u([0-9a-fA-F]{4})|%([0-9a-fA-F]{2})",
                    lambda u: chr(int(u.group(1) or u.group(2), 16)),
                    body)
            else:
                value = unquote_to_bytes(body).decode()
        except Exception:
            return m.group(0)
        return _built_key(value) or m.group(0)

    entry_src = re.sub(
        r"\[\s*(?:[\w$]+\s*\.\s*)?"
        r"(atob|decodeURIComponent|decodeURI|unescape)\s*"
        r"\(\s*(['\"`])((?:\\.|(?!\2)[^\\\n])*)\2\s*\)\s*\]",
        _transform_key, entry_src)

    def _chain_key(m):
        value = _decode_quoted(m.group(2))
        for call in re.finditer(
                r"\.\s*(\w+)\s*\(([^()]*)\)", m.group(3)):
            method, raw = call.group(1), call.group(2).strip()
            args = [_decode_quoted(a[1:-1]) if a[:1] in "'\"`"
                    else a for a in re.findall(
                        _part + r"|-?\d+", raw)]
            nums = [int(a) for a in args
                    if re.fullmatch(r"-?\d+", a)]
            try:
                if method == "split":
                    value = list(value) if not args or not args[0] \
                        else value.split(args[0])
                elif method == "reverse":
                    value = value[::-1]
                elif method == "join":
                    value = (args[0] if args else ",").join(value)
                elif method == "slice":
                    value = value[nums[0]:nums[1] if len(nums) > 1
                                  else None] if nums else value
                elif method == "substring":
                    lo = max(nums[0], 0) if nums else 0
                    hi = max(nums[1], 0) if len(nums) > 1 else None
                    if hi is not None and hi < lo:
                        lo, hi = hi, lo
                    value = value[lo:hi]
                elif method == "substr":
                    start = nums[0] if nums else 0
                    if start < 0:
                        start = max(len(value) + start, 0)
                    value = value[start:start + nums[1]] \
                        if len(nums) > 1 else value[start:]
                elif method == "replace":
                    value = value.replace(args[0], args[1], 1)
                elif method == "replaceAll":
                    value = value.replace(args[0], args[1])
                elif method == "concat":
                    value = value + "".join(args)
                elif method == "toLowerCase":
                    value = value.lower()
                elif method == "toUpperCase":
                    value = value.upper()
                elif method == "trim":
                    value = value.strip()
                elif method == "trimStart":
                    value = value.lstrip()
                elif method == "trimEnd":
                    value = value.rstrip()
                else:
                    return m.group(0)
            except Exception:
                return m.group(0)
        if not isinstance(value, str):
            return m.group(0)
        return _built_key(value) or m.group(0)

    entry_src = re.sub(
        r"\[\s*(['\"`])((?:\\.|(?!\1)[^\\\n])*)\1"
        r"((?:\s*\.\s*(?:split|reverse|join|slice|substring"
        r"|substr|replace|replaceAll|concat|toLowerCase"
        r"|toUpperCase|trim|trimStart|trimEnd)\s*\([^()]*\))+)"
        r"\s*\]", _chain_key, entry_src)

    def _reflect_get(m):
        parts = re.findall(_part, m.group(2))
        if re.sub(_part + r"|\s|\+", "", m.group(2)):
            return m.group(0)
        name = "".join(_decode_quoted(part[1:-1])
                       for part in parts)
        if not re.fullmatch(r"[\w$]+", name):
            return m.group(0)
        return m.group(1) + "['" + name + "']"

    entry_src = re.sub(
        r"\bReflect" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"get\b"
        + r"|(?:\?\." + _CALL_GAP + r")?\[['\"]get['\"]\])"
        + _CALL_GAP + r"\(\s*(" + _obj_expr + r")\s*,\s*"
        + r"((?:\s*" + _part + r"\s*\+?)+)\s*\)",
        _reflect_get, entry_src)

    def _extracted(m):
        return "(" + m.group(1) + ")"

    entry_src = re.sub(
        r"\bObject\s*\.\s*values\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)\s*\[\s*0\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*entries\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)\s*\[\s*0\s*\]"
        + r"\s*\[\s*1\s*\]", _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*\.\.\.\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\]\s*\[\s*0\s*\]", _extracted, entry_src)

    def _keyed_extract(m):
        key = m.group(1)
        if (m.group(3) or m.group(4)) != key:
            return m.group(0)
        return "(" + m.group(2) + ")"

    _tail_key = (r"\s*(?:\.\s*([\w$]+)"
                 r"|\[\s*['\"]([\w$]+)['\"]\s*\])")
    entry_src = re.sub(
        r"\bObject\s*\.\s*(?:assign\s*\(\s*(?:\{\s*\}\s*,\s*)?"
        r"|(?:freeze|seal|preventExtensions)\s*\(\s*)"
        r"\{\s*([\w$]+)\s*:\s*(" + _callee_expr + r")\s*\}\s*\)"
        + _tail_key, _keyed_extract, entry_src)
    entry_src = re.sub(
        r"\(\s*\{\s*\.\.\.\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*\}\s*\)" + _tail_key,
        _keyed_extract, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*fromEntries\s*\(\s*\[\s*\[\s*['\"]"
        r"([\w$]+)['\"]\s*,\s*(" + _callee_expr + r")\s*\]\s*\]"
        r"\s*\)" + _tail_key, _keyed_extract, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*getOwnPropertyDescriptor\s*\(\s*("
        + _obj_expr + r")\s*,\s*['\"]([\w$]+)['\"]\s*\)"
        + r"\s*(?:\.\s*value\b|\[\s*['\"]value['\"]\s*\])",
        lambda m: m.group(1) + "['" + m.group(2) + "']",
        entry_src)

    def _map_get(m):
        for entry in re.finditer(
                r"\[\s*['\"]([^'\"]*)['\"]\s*,\s*([^\]]+?)\s*\]",
                m.group(1)):
            if entry.group(1) == m.group(2):
                return "(" + entry.group(2).strip() + ")"
        return m.group(0)

    entry_src = re.sub(
        r"\bnew\s+Map\s*\(\s*\[((?:\s*\[\s*['\"][^'\"]*['\"]"
        r"\s*,\s*[^\]]+?\s*\]\s*,?)+)\]\s*\)\s*\.\s*get\s*"
        r"\(\s*['\"]([^'\"]*)['\"]\s*\)", _map_get, entry_src)
    entry_src = re.sub(
        r"\bnew\s+Set\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)\s*\.\s*(?:values|keys)\s*\(\s*\)"
        + r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        _extracted, entry_src)

    # cluster65: extraction one step further still read 0 --
    # array extraction ([require].at(0)('./x'), .pop()/.shift()/
    # .find(cb), .slice()[0], .concat()[0], Array.from/of, and
    # the callback form [require].forEach(r => r('./x'))), a
    # getter/method/class-field extraction
    # (({get r() { return require; }}).r('./x'),
    # class C { static r = require; } C.r('./x')), and a
    # spread bind/call (define.bind(...[null])([...]),
    # Function.prototype.bind.call(...[require, null])('./x'),
    # createRequire(url).call(null, ...['./x'])). Normalise
    # each to the tight callee form once, like cluster54-64;
    # lazy context, non-eager glob, a wrong getter/class key
    # and a bare bind stay uncounted through the loops below.
    # Alias assignment/destructuring stays a recorded
    # exclusion.
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
        r"(?:at\s*\(\s*(?:0|-1)\s*\)|(?:pop|shift)\s*\(\s*\)"
        r"|find\s*\(\s*(?:\(\s*[\w$]*\s*\)|[\w$]+)\s*=>"
        r"[^()]*\)|(?:slice|concat)\s*\(\s*\)\s*\[\s*0\s*\])",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*(?:from\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*\[\s*0\s*\]"
        r"|of\s*\(\s*(" + _callee_expr + r")\s*\)"
        r"\s*\[\s*0\s*\])",
        lambda m: "(" + (m.group(1) or m.group(2)) + ")",
        entry_src)

    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
        r"(?:forEach|map)\s*\(\s*\(\s*([\w$]+)\s*\)"
        r"\s*=>\s*\2\s*\(([^()]*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
        r"(?:forEach|map)\s*\(\s*([\w$]+)"
        r"\s*=>\s*\2\s*\(([^()]*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
        r"(?:forEach|map)\s*\(\s*function\s*\(\s*([\w$]+)"
        r"\s*\)\s*\{\s*(?:return\s+)?\2\s*\(([^()]*)\)"
        r"\s*;?\s*\}\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)

    def _getter_extract(m):
        if (m.group(3) or m.group(4)) != m.group(1):
            return m.group(0)
        return "(" + m.group(2) + ")"

    entry_src = re.sub(
        r"\(\s*\{\s*get\s+([\w$]+)\s*\(\s*\)\s*\{\s*"
        r"return\s+(" + _callee_expr + r")\s*;?\s*\}\s*\}"
        r"\s*\)" + _tail_key, _getter_extract, entry_src)
    entry_src = re.sub(
        r"\(\s*\{\s*([\w$]+)\s*\(\s*\)\s*\{\s*"
        r"return\s+(" + _callee_expr + r")\s*;?\s*\}\s*\}"
        r"\s*\)" + _tail_key + r"\s*\(\s*\)",
        _getter_extract, entry_src)
    entry_src = re.sub(
        r"\bclass\s+([\w$]+)\s*\{\s*static\s+([\w$]+)"
        r"\s*=\s*(" + _callee_expr + r")\s*;?\s*\}\s*"
        r"\1\s*\.\s*\2\b",
        lambda m: "(" + m.group(3) + ")", entry_src)
    entry_src = re.sub(
        r"\bclass\s+([\w$]+)\s*\{\s*([\w$]+)\s*=\s*("
        + _callee_expr + r")\s*;?\s*\}\s*new\s+\1\s*"
        r"\(\s*\)\s*\.\s*\2\b",
        lambda m: "(" + m.group(3) + ")", entry_src)
    entry_src = re.sub(
        r"\bnew\s*\(\s*class\s*\{\s*([\w$]+)\s*=\s*("
        + _callee_expr + r")\s*;?\s*\}\s*\)\s*\(\s*\)"
        + _tail_key,
        lambda m: "(" + m.group(2) + ")"
        if (m.group(3) or m.group(4)) == m.group(1)
        else m.group(0), entry_src)
    _spread_args = r"([^\[\]]*(?:\[[^\]]*\][^\[\]]*)*)"
    entry_src = re.sub(
        r"\b(bind|call|apply)\s*\(\s*\.\.\.\s*\["
        + _spread_args + r"\]\s*\)",
        r"\1(\2)", entry_src)
    entry_src = re.sub(
        r"\.\s*call\s*\(\s*(null|undefined|this|[\w$]+)"
        r"\s*,\s*\.\.\.\s*\[" + _spread_args + r"\]\s*\)",
        r".call(\1, \2)", entry_src)
    _this_arg = r"(?:null|undefined|this|[\w$]+)"
    entry_src = re.sub(
        r"\bFunction\s*(?:\.\s*prototype|\[\s*['\"]prototype"
        r"['\"]\s*\])\s*(?:\.\s*bind|\[\s*['\"]bind['\"]\s*\])"
        + r"\s*\.\s*(?:call|apply)\s*\(\s*(" + _callee_expr
        + r")\s*,\s*(?:\[\s*)?" + _this_arg + r"(?:\s*\])?\s*\)"
        + r"\s*(?=\()", _extracted, entry_src)
    entry_src = re.sub(
        r"\(\s*(" + _callee_expr + r")\s*\.\s*bind\s*\(\s*"
        + _this_arg + r"\s*\)\s*\)\s*(?=\()",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\(\s*(" + _callee_expr + r")\s*\)\s*\.\s*bind\s*\(\s*"
        + _this_arg + r"\s*\)\s*(?=\(|\.\s*(?:call|apply)\s*\()",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\b(" + _callee_expr + r")\s*\.\s*bind\s*\(\s*"
        + _this_arg + r"\s*\)\s*(?=\(|\.\s*(?:call|apply)\s*\()",
        r"\1", entry_src)

    # cluster66: extraction one step further still read 0 --
    # optional-chain extraction ([require]?.[0]?.('./x')),
    # array transforms ([require].filter(Boolean)[0],
    # .reverse()/.toReversed()/.flat()[0]), a Set/Map/
    # Object.values forEach callback, a generator/iterator
    # next().value, Object.freeze([require])[0], an extracted
    # callee called via .call, a function-declaration default
    # parameter actually invoked, new Proxy(require, {}),
    # Array.prototype.at.call([require], 0), spread of a
    # Set/Map-values, and new WeakRef(require).deref().
    # Normalise each to the tight callee form once, like
    # cluster54-65; lazy context and non-eager glob stay
    # uncounted through the loops below. Alias assignment/
    # destructuring and Function/eval construction stay
    # recorded exclusions.
    entry_src = re.sub(r"\?\.(?=\[)", "", entry_src)
    entry_src = re.sub(
        r"\?\.(?=(?:at|pop|shift|find|slice|concat|forEach"
        r"|map|filter|reverse|toReversed|flat|sort|toSorted"
        r"|values|keys|next|deref|call|apply|bind)\b)",
        ".", entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
        r"(?:at\s*\(\s*(?:0|-1)\s*\)|(?:pop|shift)\s*\(\s*\)"
        r"|find\s*\(\s*(?:\(\s*[\w$]*\s*\)|[\w$]+)\s*=>"
        r"[^()]*\)|(?:slice|concat)\s*\([^()]*\)\s*\[\s*0\s*\]"
        r"|filter\s*\([^()]*\)\s*\[\s*0\s*\]"
        r"|(?:reverse|toReversed|flat|sort|toSorted)\s*\(\s*\)"
        r"\s*\[\s*0\s*\])",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*(?:freeze|seal|preventExtensions)"
        r"\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)\s*\[\s*0\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*\.\.\.\s*new\s+Set\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*\]\s*\[\s*0\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*\.\.\.\s*new\s+Map\s*\(\s*\[\s*\[\s*"
        r"['\"][^'\"]*['\"]\s*,\s*(" + _callee_expr
        + r")\s*\]\s*\]\s*\)\s*\.\s*values\s*\(\s*\)"
        r"\s*\]\s*\[\s*0\s*\]",
        _extracted, entry_src)
    for _cb_src in (
            r"\bnew\s+Set\s*\(\s*\[\s*(" + _callee_expr
            + r")\s*\]\s*\)\s*\.\s*forEach",
            r"\bnew\s+Map\s*\(\s*\[\s*\[\s*['\"][^'\"]*"
            r"['\"]\s*,\s*(" + _callee_expr
            + r")\s*\]\s*\]\s*\)\s*\.\s*forEach",
            r"\bObject\s*\.\s*values\s*\(\s*\{\s*[\w$]+"
            r"\s*:\s*(" + _callee_expr
            + r")\s*\}\s*\)\s*\.\s*forEach"):
        entry_src = re.sub(
            _cb_src + r"\s*\(\s*\(\s*([\w$]+)\s*\)"
            r"\s*=>\s*\2\s*\(([^()]*)\)\s*\)",
            lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
            entry_src)
        entry_src = re.sub(
            _cb_src + r"\s*\(\s*([\w$]+)"
            r"\s*=>\s*\2\s*\(([^()]*)\)\s*\)",
            lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
            entry_src)
    entry_src = re.sub(
        r"\(\s*function\s*\*\s*\(\s*\)\s*\{\s*yield\s+("
        + _callee_expr + r")\s*;?\s*\}\s*\)\s*\(\s*\)"
        r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\[\s*Symbol"
        r"\s*\.\s*iterator\s*\]\s*\(\s*\)\s*\.\s*next"
        r"\s*\(\s*\)\s*\.\s*value\b",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\[\s*0\s*\]"
        r"\s*\.\s*call\s*\(\s*" + _this_arg
        + r"\s*,\s*([^()]*)\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bfunction\s+([\w$]+)\s*\(\s*([\w$]+)\s*=\s*("
        + _callee_expr + r")\s*\)\s*\{\s*(?:return\s+)?\2"
        r"\s*\(([^()]*)\)\s*;?\s*\}\s*\1\s*\(\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Proxy\s*\(\s*(" + _callee_expr
        + r")\s*,\s*\{\s*\}\s*\)",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*prototype\s*\.\s*"
        r"(?:at\s*\.\s*call\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*,\s*(?:0|-1)\s*\)"
        r"|(?:pop|shift)\s*\.\s*call\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\))",
        lambda m: "(" + (m.group(1) or m.group(2)) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+WeakRef\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\.\s*deref\s*\(\s*\)",
        _extracted, entry_src)
    # cluster67: a callee bound through an IIFE parameter still
    # read 0 -- plain ((r) => r('./x'))(require), destructured
    # (({r}) => r('./x'))({r: require}) / (([r]) => r('./x'))
    # ([require]), rest ((...a) => a[0]('./x'))(require), the
    # arguments object, and a default parameter called in the
    # body ((r = require) => r('./x'))(). A with-statement
    # binding, a Proxy get trap returning the callee, an array
    # .with/.fill extraction, and the Node-internal loaders
    # module.constructor._load / process.dlopen read 0 too.
    # Normalise each to the tight callee form once, like
    # cluster54-66; lazy context and non-eager glob stay
    # uncounted through the loops below. Alias assignment/
    # destructuring outside an immediately-invoked literal and
    # Function/eval construction stay recorded exclusions.
    _iife_body = r"\s*(?:=>\s*|\{\s*(?:return\s+)?)"
    entry_src = re.sub(
        r"\(\s*\(\s*([\w$]+)\s*\)" + _iife_body
        + r"\1\s*\(([^()]*)\)\s*;?\s*\}?\s*\)"
        + r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*function\s*\(\s*([\w$]+)\s*\)\s*\{\s*"
        r"(?:return\s+)?\1\s*\(([^()]*)\)\s*;?\s*\}\s*\)"
        + r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*\(\s*([\w$]+)\s*=\s*(" + _callee_expr
        + r")\s*\)\s*=>\s*\1\s*\(([^()]*)\)\s*\)"
        + r"\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*\(\s*\{\s*([\w$]+)(?:\s*:\s*([\w$]+))?\s*\}"
        + r"\s*\)\s*=>\s*([\w$]+)\s*\(([^()]*)\)\s*\)"
        + r"\s*\(\s*\{\s*\1\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)",
        lambda m: "(" + m.group(5) + ")(" + m.group(4) + ")"
        if m.group(3) == (m.group(2) or m.group(1))
        else m.group(0), entry_src)
    entry_src = re.sub(
        r"\(\s*\(\s*\[\s*([\w$]+)\s*\]\s*\)\s*=>\s*\1"
        + r"\s*\(([^()]*)\)\s*\)\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*\(\s*\.\.\.\s*([\w$]+)\s*\)\s*=>\s*\1"
        + r"\s*\[\s*0\s*\]\s*\(([^()]*)\)\s*\)"
        + r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*function\s*\(\s*\)\s*\{\s*(?:return\s+)?"
        + r"arguments\s*\[\s*0\s*\]\s*\(([^()]*)\)\s*;?"
        + r"\s*\}\s*\)\s*\(\s*(" + _callee_expr
        + r")\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bwith\s*\(\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)\s*\1\s*\(([^()]*)\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Proxy\s*\(\s*\{\s*\}\s*,\s*\{\s*get"
        + r"\s*(?::\s*\(\s*[\w$]*\s*\)\s*=>\s*|"
        + r"\(\s*[\w$]*\s*\)\s*\{\s*return\s+)("
        + _callee_expr + r")\s*;?\s*\}?\s*\}\s*\)"
        + _tail_key,
        _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*with"
        + r"\s*\([^()]*\)\s*\[\s*0\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"(?:\bArray\s*\(\s*\d+\s*\)|\[[^\]]*\])\s*\.\s*"
        + r"fill\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\[\s*0\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bmodule\s*\.\s*constructor\s*\.\s*_load\s*\(",
        "require(", entry_src)
    entry_src = re.sub(
        r"\bprocess\s*\.\s*dlopen\s*\(\s*[\w$]+\s*,\s*",
        "require(", entry_src)
    # cluster68: extraction one step further still read 0 -- a
    # tagged-template callee (require`./x`, window.require`./x`,
    # require.resolve/include/context`./x`, importScripts`./x`,
    # __webpack_require__`./x`, createRequire(url)`./x`), a
    # Promise/async extraction (Promise.resolve(require).then
    # (r => r('./x')), Promise.all([require]).then(([r]) =>
    # r('./x')), new Promise(res => res(require)).then(...),
    # (await Promise.resolve(require))('./x'), (await (async
    # () => require)())('./x')), callback residue ([require]
    # .flatMap/.some/.every/.filter/.find/.reduce callback,
    # Object.values({r: require}).map/.flatMap/.filter,
    # Object.entries({r: require}).forEach/.map with a
    # destructured entry, Array.from([require], r => r('./x'))),
    # and a computed key extracted from a literal container
    # (window[['require'][0]]('./x'), window[Object.keys
    # ({require: 1})[0]]('./x'), require[['context'][0]]).
    # Normalise each to the tight callee form once, like
    # cluster54-67; lazy context and non-eager glob stay
    # uncounted through the loops below (a tagged glob has no
    # eager option and is not normalised). Alias assignment/
    # destructuring outside an immediately-invoked literal and
    # Function/eval construction stay recorded exclusions.
    _tmpl = r"`(?:\\.|[^`\\])*`"
    entry_src = re.sub(
        r"(\brequire(?:\s*\.\s*(?:context|include|resolve)\b)?"
        r"|\bimportScripts\b|\b__webpack_require__\b)"
        + _CALL_GAP + r"\)?" + _CALL_GAP + _tmpl,
        r"\1('x')", entry_src)
    entry_src = re.sub(
        r"(\bcreateRequire\s*\([^()]*\))" + _CALL_GAP + _tmpl,
        r"\1('x')", entry_src)

    def _cb_call(base):
        return (
            r"\s*\(\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))"
            r"\s*=>\s*(?:" + chr(92) + str(base + 1) + "|"
            + chr(92) + str(base + 2)
            + r")\s*\(((?:[^()]|\([^()]*\))*)\s*\)")
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\.\s*then" + _cb_call(1),
        lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\.\s*then\s*\(\s*function\s*"
        + r"\(\s*([\w$]+)\s*\)\s*\{\s*(?:return\s+)?\2"
        + r"\s*\(([^()]*)\)\s*;?\s*\}\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Promise\s*\(\s*(?:\(\s*([\w$]+)\s*\)"
        + r"|([\w$]+))\s*=>\s*(?:\1|\2)\s*\(\s*("
        + _callee_expr + r")\s*\)\s*\)\s*\.\s*then"
        + _cb_call(3),
        lambda m: "(" + m.group(3) + ")(" + m.group(6) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*all\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)\s*\.\s*then\s*\(\s*\(\s*\[\s*([\w$]+)"
        + r"\s*\]\s*\)\s*=>\s*\2\s*\(([^()]*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*await\s+Promise\s*\.\s*resolve\s*\(\s*("
        + _callee_expr + r")\s*\)\s*\)", _extracted, entry_src)
    entry_src = re.sub(
        r"\(\s*await\s*\(\s*async\s*\(\s*\)\s*=>\s*"
        r"(?:\{\s*return\s+)?(" + _callee_expr
        + r")\s*;?\s*\}?\s*\)\s*\(\s*\)\s*\)",
        _extracted, entry_src)
    for _src in (
            r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*"
            r"(?:flatMap|some|every|filter|find)",
            r"\bObject\s*\.\s*values\s*\(\s*\{\s*[\w$]+\s*:\s*("
            + _callee_expr + r")\s*\}\s*\)\s*\.\s*"
            r"(?:map|flatMap|filter|some|every|find)"):
        entry_src = re.sub(
            _src + _cb_call(1),
            lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
            entry_src)
        entry_src = re.sub(
            _src + r"\s*\(\s*function\s*\(\s*([\w$]+)\s*\)"
            + r"\s*\{\s*(?:return\s+)?\2\s*\(([^()]*)\)"
            + r"\s*;?\s*\}\s*\)",
            lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
            entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*reduce\s*\(\s*"
        + r"\(\s*[\w$]+\s*,\s*([\w$]+)\s*\)\s*=>\s*\2\s*"
        + r"\(([^()]*)\)\s*(?:,[^()]*)?\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*entries\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)\s*\.\s*"
        + r"(?:forEach|map|flatMap|filter)\s*\(\s*"
        + r"(?:\(\s*\[\s*[\w$]+\s*,\s*([\w$]+)\s*\]\s*\)"
        + r"|function\s*\(\s*\[\s*[\w$]+\s*,\s*([\w$]+)"
        + r"\s*\]\s*\)\s*\{)\s*(?:=>\s*|(?:return\s+)?)"
        + r"(?:\2|\3)\s*\(([^()]*)\)\s*;?\s*\}?\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*from\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*,\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))"
        + r"\s*=>\s*(?:\2|\3)\s*\(([^()]*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*\[\s*(['\"])([\w$]+)\1\s*\]\s*\[\s*0\s*\]\s*\]",
        r"['\2']", entry_src)
    entry_src = re.sub(
        r"\[\s*Object\s*\.\s*keys\s*\(\s*\{\s*([\w$]+)\s*:"
        + r"[^}]*\}\s*\)\s*\[\s*0\s*\]\s*\]",
        r"['\1']", entry_src)
    # cluster69: extraction one step further still read 0 -- a
    # for-of loop over a literal container holding the callee
    # (for (const r of [require]) r('./x'), Object.values/Set/
    # Map.values sources, destructured Object.entries/Map
    # entries), an iterator step ([require].values().next()
    # .value('./x'), [require].entries().next().value[1],
    # Set/Map/Object.entries iterator forms), and
    # Proxy.revocable(require, {}).proxy('./x'). Normalise
    # each to the tight callee form once, like cluster54-68;
    # lazy context and non-eager glob stay uncounted through
    # the loops below, a wrong iterator slot (array/Map
    # entries value[0] is the index/key) is not normalised,
    # and alias assignment stays a recorded exclusion.
    _iter_tail = (r"\s*\.\s*(?:values|entries)\s*\(\s*\)"
                  r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b")
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*values\s*"
        r"\(\s*\)\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        _extracted, entry_src)
    entry_src = re.sub(
        r"(?:\[\s*(" + _callee_expr + r")\s*\]"
        r"|\bnew\s+Map\s*\(\s*\[\s*\[\s*['\"][^'\"]*['\"]\s*,\s*("
        + _callee_expr + r")\s*\]\s*\]\s*\)"
        r"|\bObject\s*\.\s*entries\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\))"
        + _iter_tail + r"\s*\[\s*1\s*\]",
        lambda m: "(" + (m.group(1) or m.group(2)
                         or m.group(3)) + ")", entry_src)
    entry_src = re.sub(
        r"\bnew\s+Set\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)" + _iter_tail + r"\s*\[\s*[01]\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\bProxy\s*\.\s*revocable\s*\(\s*(" + _callee_expr
        + r")\s*,\s*\{[^{}]*\}\s*\)\s*\.\s*proxy\b",
        _extracted, entry_src)
    _for_src = (
        r"(?:\[\s*(" + _callee_expr + r")\s*\]"
        r"|\bObject\s*\.\s*values\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)"
        r"|\bnew\s+Set\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)"
        r"|\bnew\s+Map\s*\(\s*\[\s*\[\s*['\"][^'\"]*['\"]\s*,\s*("
        + _callee_expr + r")\s*\]\s*\]\s*\)\s*\.\s*values"
        r"\s*\(\s*\))")
    entry_src = re.sub(
        r"\bfor\s*\(\s*(?:const|let|var)\s+([\w$]+)\s+of\s+"
        + _for_src
        + r"\s*\)\s*(?:\{\s*(?:return\s+)?)?\1\s*"
        + r"\(((?:[^()]|\([^()]*\))*)\)\s*;?\s*\}?",
        lambda m: "(" + (m.group(2) or m.group(3) or m.group(4)
                         or m.group(5)) + ")(" + m.group(6) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bfor\s*\(\s*(?:const|let|var)\s+\[\s*[\w$]+\s*,\s*"
        r"([\w$]+)\s*\]\s+of\s+"
        r"(?:\bObject\s*\.\s*entries\s*\(\s*\{\s*[\w$]+\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)"
        r"|\bnew\s+Map\s*\(\s*\[\s*\[\s*['\"][^'\"]*['\"]\s*,\s*("
        + _callee_expr + r")\s*\]\s*\]\s*\))"
        + r"\s*\)\s*(?:\{\s*(?:return\s+)?)?\1\s*"
        + r"\(((?:[^()]|\([^()]*\))*)\)\s*;?\s*\}?",
        lambda m: "(" + (m.group(2) or m.group(3)) + ")("
        + m.group(4) + ")", entry_src)
    # cluster70: extraction one step further still read 0 -- the
    # callee handed over as a callback instead of called
    # (['./x'].forEach/map/filter/flatMap(require), Array.from
    # (['./x'], require), Promise.resolve('./x').then(require),
    # setTimeout(require, 0, './x')), Promise combinators and an
    # identity then-chain (Promise.race/any([require]).then
    # (r => r('./x')), Promise.allSettled([require]).then
    # (([{value: r}]) => r('./x')), Promise.resolve(require)
    # .then(r => r).then(r => r('./x'))), a callee nested one
    # container deeper ([[require]][0][0], [{r: require}][0].r,
    # ({a: {r: require}}).a.r), the plural descriptors form
    # (Object.getOwnPropertyDescriptors({r: require}).r.value,
    # ...Descriptors(window).require.value), a Set/Map-values
    # Symbol.iterator step, a named generator declaration
    # (function* g() { yield require; } g().next().value), and
    # webpack's escape hatch __non_webpack_require__('./x').
    # Normalise each to the tight callee form once, like
    # cluster54-69; short-circuit iteration (some/every/find/
    # findIndex) guarantees only the first literal, lazy context
    # and non-eager glob stay uncounted through the loops below,
    # and alias assignment / variable path lists / System.import
    # (async, like dynamic import) stay recorded exclusions.
    _str_lit = r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\""
    _path_list = (r"\[((?:\s*(?:" + _str_lit + r")\s*,?)+)\]")

    def _callback_calls(callee, body, first_only=False):
        lits = re.findall(_str_lit, body)
        if first_only:
            lits = lits[:1]
        return ";".join("(" + callee + ")(" + lit + ")"
                        for lit in lits)

    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:some|every|find|findIndex)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1), True),
        entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*values\s*\(\s*\{((?:\s*[\w$]+\s*:\s*(?:"
        + _str_lit + r")\s*,?)+)\}\s*\)\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: ";".join(
            "(" + m.group(2) + ")(" + lit + ")"
            for lit in re.findall(r":\s*(" + _str_lit + r")",
                                  m.group(1))),
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Set\s*\(" + _path_list + r"\s*\)\s*\.\s*forEach"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*from\s*\(" + _path_list + r"\s*,\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _str_lit + r"|"
        + _path_list + r")\s*\)\s*\.\s*then\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:(?:window|globalThis|self)\s*\.\s*)?"
        r"set(?:Timeout|Interval)\s*\(\s*(" + _callee_expr
        + r")\s*,\s*[^,()]+,\s*(" + _str_lit + r"|" + _path_list
        + r")(?:\s*,[^()]*)?\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*(?:race|any)\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*\.\s*then"
        + _cb_call(1),
        lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*allSettled\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*\.\s*then\s*\(\s*"
        r"\(\s*\[\s*\{\s*value\s*:\s*([\w$]+)\s*\}\s*\]"
        r"\s*\)\s*=>\s*\2\s*\(((?:[^()]|\([^()]*\))*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\.\s*then\s*\(\s*(?:\(\s*([\w$]+)\s*\)"
        r"|([\w$]+))\s*=>\s*(?:\{\s*return\s+)?(?:\2|\3)"
        r"\s*;?\s*\}?\s*\)\s*\.\s*then" + _cb_call(3),
        lambda m: "(" + m.group(1) + ")(" + m.group(6) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*\[\s*(" + _callee_expr + r")\s*\]\s*\]"
        r"\s*\[\s*0\s*\]\s*\[\s*0\s*\]",
        _extracted, entry_src)

    def _nested_keyed(m):
        if (m.group(3) or m.group(4)) != m.group(1):
            return m.group(0)
        return "(" + m.group(2) + ")"

    entry_src = re.sub(
        r"\[\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\]\s*\[\s*0\s*\]" + _tail_key,
        _nested_keyed, entry_src)

    def _nested_two_keyed(m):
        if (m.group(4) or m.group(5)) != m.group(1):
            return m.group(0)
        if (m.group(6) or m.group(7)) != m.group(2):
            return m.group(0)
        return "(" + m.group(3) + ")"

    entry_src = re.sub(
        r"\(\s*\{\s*([\w$]+)\s*:\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*\}\s*\)" + _tail_key
        + _tail_key, _nested_two_keyed, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*getOwnPropertyDescriptors\s*\(\s*\{"
        r"\s*([\w$]+)\s*:\s*(" + _callee_expr + r")\s*\}\s*\)"
        + _tail_key
        + r"\s*(?:\.\s*value\b|\[\s*['\"]value['\"]\s*\])",
        _nested_keyed, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*getOwnPropertyDescriptors\s*\(\s*("
        + _obj_expr + r")\s*\)" + _tail_key
        + r"\s*(?:\.\s*value\b|\[\s*['\"]value['\"]\s*\])",
        lambda m: m.group(1) + "['" + (m.group(2) or m.group(3))
        + "']", entry_src)
    entry_src = re.sub(
        r"(?:\bnew\s+Set\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)|\bnew\s+Map\s*\(\s*\[\s*\[\s*"
        r"['\"][^'\"]*['\"]\s*,\s*(" + _callee_expr
        + r")\s*\]\s*\]\s*\)\s*\.\s*values\s*\(\s*\))"
        r"\s*\[\s*Symbol\s*\.\s*iterator\s*\]\s*\(\s*\)"
        r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        lambda m: "(" + (m.group(1) or m.group(2)) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bfunction\s*\*\s*([\w$]+)\s*\(\s*\)\s*\{\s*yield"
        r"\s+(" + _callee_expr + r")\s*;?\s*\}\s*\1\s*\(\s*\)"
        r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        lambda m: "(" + m.group(2) + ")", entry_src)
    entry_src = re.sub(
        r"\b__non_webpack_require__\b" + _CALL_GAP + _tmpl,
        "__webpack_require__('x')", entry_src)
    entry_src = re.sub(r"\b__non_webpack_require__\b",
                       "__webpack_require__", entry_src)
    # cluster71: extraction one step further still read 0 -- a
    # bound/partial callee handed to a scheduler or then
    # (setTimeout/queueMicrotask/requestAnimationFrame
    # (require.bind(null, './x')), Promise.resolve().then
    # (require.bind(null, './x')), _.partial/_.bind(require,
    # ...)()), the callee as callback on residual receivers
    # (new Map([['k', './x']]).forEach(require) -- Map forEach
    # passes the value first, ['./b', './a'].sort/toSorted
    # (require), './x'.replace(/.*/, require), new Promise
    # (res => res('./x')).then(require), ['./a', './b']
    # .reduce/reduceRight(require)), a default-parameter or
    # setter invocation beyond the plain function declaration
    # (class/object method, function/class constructor, async
    # arrow and generator IIFEs, a named generator with a
    # default, ({set r(v) { v('./x'); }}).r = require), async
    # iteration and iterator helpers (async function* yield,
    # for await over a literal container, [require].values()
    # .map/.forEach, Iterator.from([require]).forEach,
    # Array.fromAsync([require]).then(([r]) => r('./x'))),
    # and a defineProperty getter / setPrototypeOf extraction
    # (Object.create already counted). Normalise each to the
    # tight callee form once, like cluster54-70; a bound lazy
    # context / non-eager glob, a single-element sort/reduce
    # (comparator/reducer never called), a wrong
    # defineProperty/setPrototypeOf key, an uncalled method
    # and a bare bind stay uncounted through the loops below.
    _bound_args = (r"\(\s*(" + _callee_expr + r")\s*\.\s*bind"
                   r"\s*\(\s*[^,()]+,\s*((" + _str_lit + r")"
                   r"(?:\s*,\s*(?:"
                   + _str_lit + r"|true|false))*)\s*\)")
    entry_src = re.sub(
        r"\b(?:(?:window|globalThis|self)\s*\.\s*)?"
        r"(?:setTimeout|setInterval|queueMicrotask"
        r"|requestAnimationFrame)\s*" + _bound_args
        + r"(?:\s*,[^()]*)?\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\.\s*then\s*" + _bound_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:partial|bind)\s*\(\s*(" + _callee_expr
        + r")\s*,\s*(?:[^,()]+,\s*)?((" + _str_lit + r")"
        r"(?:\s*,\s*(?:"
        + _str_lit + r"|true|false))*)\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)

    def _map_for_each(m):
        values = [v for _k, v in re.findall(
            r"\[\s*(" + _str_lit + r")\s*,\s*(" + _str_lit
            + r")\s*\]", m.group(1))]
        return ";".join("(" + m.group(2) + ")(" + v + ")"
                        for v in values)

    entry_src = re.sub(
        r"\bnew\s+Map\s*\(\s*\[((?:\s*\[\s*(?:"
        + _str_lit + r")\s*,\s*(?:"
        + _str_lit + r")\s*\]\s*,?)+)\]\s*\)\s*\.\s*forEach"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        _map_for_each, entry_src)

    def _first_literal_only(m):
        lits = re.findall(_str_lit, m.group(1))
        if len(lits) < 2:
            return m.group(0)
        return "(" + m.group(2) + ")(" + lits[0] + ")"

    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:sort|toSorted|reduce"
        r"|reduceRight)\s*\(\s*(" + _callee_expr + r")\s*\)",
        _first_literal_only, entry_src)
    entry_src = re.sub(
        r"(['\"]\.{1,2}/[^'\"]*['\"])\s*\.\s*replace(?:All)?"
        r"\s*\(\s*(?:/(?:\\.|[^/\\\n])*/[a-z]*|"
        + _str_lit + r")\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Promise\s*\(\s*(?:\(\s*([\w$]+)\s*\)"
        r"|([\w$]+))\s*=>\s*(?:\1|\2)\s*\(\s*(" + _str_lit
        + r"|" + _path_list + r")\s*\)\s*\)\s*\.\s*then"
        r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(5) + ")(" + m.group(3) + ")",
        entry_src)
    def _default_call(base=0):
        return (
            r"\(\s*([\w$]+)\s*=\s*(" + _callee_expr
            + r")\s*\)\s*\{\s*(?:return\s+)?"
            + chr(92) + str(base + 1)
            + r"\s*\(((?:[^()]|\([^()]*\))*)\)"
            r"\s*;?\s*\}")
    entry_src = re.sub(
        r"\(\s*\{\s*([\w$]+)\s*" + _default_call(1)
        + r"\s*\}\s*\)\s*\.\s*\1\s*\(\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bclass\s+([\w$]+)\s*\{\s*([\w$]+)\s*"
        + _default_call(2)
        + r"\s*\}\s*new\s+\1\s*\(\s*\)\s*\.\s*\2\s*\(\s*\)",
        lambda m: "(" + m.group(4) + ")(" + m.group(5) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s*\(\s*function\s*(?:[\w$]+)?\s*"
        + _default_call() + r"\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s*\(?\s*class\s*(?:[\w$]+)?\s*\{\s*"
        r"constructor\s*" + _default_call() + r"\s*\}\s*\)?",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*async\s*\(\s*([\w$]+)\s*=\s*(" + _callee_expr
        + r")\s*\)\s*=>\s*(?:\{\s*(?:return\s+)?)?\1\s*"
        + r"\(((?:[^()]|\([^()]*\))*)\)\s*;?\s*\}?\s*\)"
        + r"\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*function\s*\*\s*(?:[\w$]+)?\s*"
        + _default_call() + r"\s*\)\s*\(\s*\)\s*\.\s*next"
        r"\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bfunction\s*\*\s*([\w$]+)\s*" + _default_call(1)
        + r"\s*\1\s*\(\s*\)\s*\.\s*next\s*\(\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*\{\s*set\s+[\w$]+\s*\(\s*([\w$]+)\s*\)\s*"
        r"\{\s*\1\s*\(((?:[^()]|\([^()]*\))*)\)\s*;?\s*\}"
        r"\s*\}\s*\)\s*\.\s*[\w$]+\s*=\s*(" + _callee_expr
        + r")\b",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\basync\s+function\s*\*\s*([\w$]+)\s*\(\s*\)\s*"
        r"\{\s*yield\s+(" + _callee_expr + r")\s*;?\s*\}"
        r"\s*\(\s*await\s+\1\s*\(\s*\)\s*\.\s*next\s*\(\s*\)"
        r"\s*\)\s*\.\s*value\b",
        lambda m: "(" + m.group(2) + ")", entry_src)
    entry_src = re.sub(
        r"\basync\s+function\s*\*\s*([\w$]+)\s*\(\s*\)\s*"
        r"\{\s*yield\s+(" + _callee_expr + r")\s*;?\s*\}"
        r"\s*\1\s*\(\s*\)\s*\.\s*next\s*\(\s*\)\s*\.\s*then"
        r"\s*\(\s*\(\s*\{\s*value\s*:\s*([\w$]+)\s*\}\s*\)"
        r"\s*=>\s*\3\s*\(((?:[^()]|\([^()]*\))*)\)\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bfor\s+await\s*\(\s*(?:const|let|var)\s+([\w$]+)"
        r"\s+of\s+" + _for_src
        + r"\s*\)\s*(?:\{\s*(?:return\s+)?)?\1\s*"
        + r"\(((?:[^()]|\([^()]*\))*)\)\s*;?\s*\}?",
        lambda m: "(" + (m.group(2) or m.group(3)
                         or m.group(4) or m.group(5))
        + ")(" + m.group(6) + ")", entry_src)
    for _src in (
            r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*values"
            r"\s*\(\s*\)\s*\.\s*(?:map|filter|flatMap|forEach)",
            r"\bIterator\s*\.\s*from\s*\(\s*\[\s*("
            + _callee_expr + r")\s*\]\s*\)\s*\.\s*"
            r"(?:map|filter|flatMap|forEach)"):
        entry_src = re.sub(
            _src + _cb_call(1),
            lambda m: "(" + m.group(1) + ")(" + m.group(4)
            + ")", entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*fromAsync\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*\.\s*then\s*\(\s*"
        r"\(\s*\[\s*([\w$]+)\s*\]\s*\)\s*=>\s*\2\s*"
        r"\(((?:[^()]|\([^()]*\))*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*defineProperty\s*\(\s*\{\s*\}\s*,"
        r"\s*['\"]([\w$]+)['\"]\s*,\s*\{\s*get\s*(?:"
        r":\s*(?:\(\s*\)\s*=>|function\s*\(\s*\)\s*\{)"
        r"\s*(?:return\s+)?|\s*\(\s*\)\s*\{\s*(?:return\s+)?)"
        r"(" + _callee_expr + r")\s*;?\s*\}?\s*\}\s*\)"
        + _tail_key, _nested_keyed, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*setPrototypeOf\s*\(\s*\{\s*\}\s*,"
        r"\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)" + _tail_key, _nested_keyed, entry_src)
    # cluster72: extraction one step further still read 0 -- a
    # bound callee handed to a residual scheduler/listener/
    # observer (requestIdleCallback/setImmediate/scheduler
    # .postTask(require.bind(null, './x')), new
    # IntersectionObserver/MutationObserver/ResizeObserver
    # (require.bind(null, './x')), addEventListener('click',
    # require.bind(null, './x')), navigator.locks.request
    # ('x', require.bind(null, './x'))), a direct callee+path
    # scheduler call (Promise.try(require, './x'),
    # setImmediate(require, './x'), process.nextTick(require,
    # './x'), Promise.try(require.bind(null, './x'))), a
    # descriptor extraction (Object.defineProperties({},
    # {r: {value: require}}).r('./x'), the get form,
    # Object.create(null, {r: {value: require}}).r('./x'),
    # Reflect.get({r: require}, 'r')('./x'), _.get/_.result/
    # _.property, Map.prototype.get.call(new Map([['r',
    # require]]), 'r')('./x'), Set/Map.prototype.values.call
    # (...).next().value('./x')), a unary-prefix IIFE
    # (!function(r) { r('./x'); }(require), void/typeof/+/-/~
    # and async/default-parameter/arrow forms), and a bracket
    # numeric/template key or flat depth ([require]['0'] /
    # [+0] / [0.0] / [0x0] / [`0`]('./x'), ({r: require})
    # [`r`]('./x'), [require].flat(1)[0]('./x'),
    # [[require]].flat(2)[0]('./x')). Normalise each to the
    # tight callee form once, like cluster54-71; a bound lazy
    # context / non-eager glob, a wrong descriptor/Reflect/
    # Map/template key, an uncalled unary function and a
    # nested flat(0) (element is still an array) stay
    # uncounted through the loops below. Alias assignment and
    # Function/eval construction stay recorded exclusions.
    entry_src = re.sub(
        r"\b(?:(?:window|globalThis|self)\s*\.\s*)?"
        r"(?:requestIdleCallback|setImmediate"
        r"|scheduler\s*\.\s*postTask)\s*" + _bound_args
        + r"(?:\s*,[^()]*)?\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bprocess\s*\.\s*nextTick\s*" + _bound_args
        + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+(?:IntersectionObserver|MutationObserver"
        r"|ResizeObserver|PerformanceObserver"
        r"|ReportingObserver)\s*" + _bound_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    _bound_second = (
        r"\(\s*(?:" + _str_lit + r")\s*,\s*\(?\s*(" + _callee_expr
        + r")\s*\.\s*bind\s*\(\s*[^,()]+,\s*((" + _str_lit
        + r")(?:\s*,\s*(?:" + _str_lit + r"|true|false))*)"
        + r"\s*\)\s*\)?(?:\s*,[^()]*)?\)")
    entry_src = re.sub(
        r"(?:\baddEventListener|\bnavigator\s*\.\s*locks"
        r"\s*\.\s*request)\s*" + _bound_second,
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*try\s*\(\s*(" + _callee_expr
        + r")\s*,\s*(" + _str_lit + r"|" + _path_list
        + r")((?:\s*,[^()]*)?)\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2)
        + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*try\s*" + _bound_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:setImmediate|process\s*\.\s*nextTick)\s*\(\s*("
        + _callee_expr + r")\s*,\s*(" + _str_lit + r"|"
        + _path_list + r")((?:\s*,[^()]*)?)\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2)
        + m.group(4) + ")",
        entry_src)
    _desc_tail = r"(?:\s*,\s*[\w$]+\s*:\s*[^,{}]+)*\s*\}\s*\}\s*\)"
    for _desc_src in (
            r"\bObject\s*\.\s*defineProperties\s*\(\s*\{\s*\}"
            r"\s*,\s*",
            r"\bObject\s*\.\s*create\s*\(\s*(?:null|\{\s*\})"
            r"\s*,\s*"):
        entry_src = re.sub(
            _desc_src + r"\{\s*([\w$]+)\s*:\s*\{\s*value\s*:\s*("
            + _callee_expr + r")" + _desc_tail + _tail_key,
            _nested_keyed, entry_src)
        entry_src = re.sub(
            _desc_src + r"\{\s*([\w$]+)\s*:\s*\{\s*get\s*(?:"
            r":\s*(?:\(\s*\)\s*=>|function\s*\(\s*\)\s*\{)"
            r"\s*(?:return\s+)?|\s*\(\s*\)\s*\{\s*"
            r"(?:return\s+)?)(" + _callee_expr
            + r")\s*;?\s*\}?\s*\}\s*\}\s*\)" + _tail_key,
            _nested_keyed, entry_src)

    def _literal_get(m):
        if m.group(1) != m.group(3):
            return m.group(0)
        return "(" + m.group(2) + ")"

    entry_src = re.sub(
        r"\b(?:Reflect\s*\.\s*get|_\s*\.\s*(?:get|result))"
        r"\s*\(\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*,\s*['\"]([\w$]+)['\"]\s*\)",
        _literal_get, entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*property\s*\(\s*['\"]([\w$]+)['\"]\s*\)"
        r"\s*\(\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)",
        lambda m: "(" + m.group(3) + ")"
        if m.group(1) == m.group(2) else m.group(0), entry_src)
    entry_src = re.sub(
        r"\bMap\s*\.\s*prototype\s*\.\s*get\s*\.\s*call\s*\(\s*"
        r"new\s+Map\s*\(\s*\[\s*\[\s*['\"]([\w$]+)['\"]\s*,\s*("
        + _callee_expr + r")\s*\]\s*\]\s*\)\s*,\s*['\"]([\w$]+)"
        r"['\"]\s*\)",
        lambda m: "(" + m.group(2) + ")"
        if m.group(1) == m.group(3) else m.group(0), entry_src)
    entry_src = re.sub(
        r"\b(?:Set|Map)\s*\.\s*prototype\s*\.\s*values\s*\.\s*call"
        r"\s*\(\s*new\s+(?:Set\s*\(\s*\[\s*(" + _callee_expr
        + r")\s*\]\s*\)|Map\s*\(\s*\[\s*\[\s*['\"][^'\"]*['\"]"
        r"\s*,\s*(" + _callee_expr + r")\s*\]\s*\]\s*\))\s*\)"
        r"\s*\.\s*next\s*\(\s*\)\s*\.\s*value\b",
        lambda m: "(" + (m.group(1) or m.group(2)) + ")",
        entry_src)
    entry_src = re.sub(
        r"(?:[!+~-]|\bvoid|\btypeof|\bdelete)\s*"
        r"(?:async\s+)?function\s*(?:[\w$]+)?\s*\(\s*([\w$]+)\s*\)"
        r"\s*\{\s*(?:return\s+)?\1\s*\(([^()]*)\)\s*;?\s*\}"
        r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"(?:[!+~-]|\bvoid|\btypeof|\bdelete)\s*"
        r"(?:async\s+)?function\s*(?:[\w$]+)?\s*\(\s*([\w$]+)\s*=\s*("
        + _callee_expr + r")\s*\)\s*\{\s*(?:return\s+)?\1\s*"
        r"\(([^()]*)\)\s*;?\s*\}\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"(?:[!+~-]|\bvoid|\btypeof|\bdelete)\s*\(\s*"
        r"(?:async\s*)?\(\s*([\w$]+)\s*\)\s*=>\s*\1\s*"
        r"\(([^()]*)\)\s*\)\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\[\s*"
        r"(?:['\"`]0['\"`]|\+?0+(?:\.0+)?|0[xX]0|0[bB]0|0[oO]0)"
        r"\s*\]", _extracted, entry_src)
    entry_src = re.sub(
        r"\(\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)\s*\[\s*`([\w$]+)`\s*\]",
        lambda m: "(" + m.group(2) + ")"
        if m.group(1) == m.group(3) else m.group(0), entry_src)
    entry_src = re.sub(
        r"\[\s*(" + _callee_expr + r")\s*\]\s*\.\s*flat\s*"
        r"\([^()]*\)\s*\[\s*0\s*\]", _extracted, entry_src)
    entry_src = re.sub(
        r"\[\s*\[\s*(" + _callee_expr + r")\s*\]\s*\]\s*\.\s*flat"
        r"\s*\(\s*(?:[1-9]\d*|Infinity)?\s*\)\s*\[\s*0\s*\]",
        _extracted, entry_src)
    # cluster73: extraction one step further still read 0 -- a
    # lodash/ramda deferred or partial combinator (_.defer/
    # _.delay(require, './x'), _.wrap('./x', require)(),
    # _.times(1, require.bind(null, './x')), _.partialRight/
    # R.partial/R.partialRight(require, ['./x'])(), R.tap/
    # R.apply/R.call/R.applyTo, R.bind/_.ary/_.rearg/
    # _.overArgs(require, ...)('./x')), a prototype iterator
    # borrowed with .call (Array.prototype.forEach.call
    # (['./x'], require), [].map.call, Set/Map.prototype
    # .forEach.call), a path bound in a later bind
    # (require.bind(null).bind(null, './x')()), an
    # event-emitter bound handler (emitter.on/once/
    # addListener/prependListener('x', require.bind(null,
    # './x')), el.onclick = require.bind(null, './x')), and a
    # lodash object-copy extraction (_.assign/_.defaults/
    # _.merge/_.extend({}, {r: require}).r('./x'),
    # _.pick({r: require}, 'r').r('./x'), _.omit(...).r).
    # Normalise each to the tight callee form once, like
    # cluster54-72; a bound lazy context / non-eager glob, a
    # wrong copy/pick/omit key, a bare double bind and
    # short-circuit iteration past the first literal stay
    # uncounted through the loops below. Alias assignment and
    # Function/eval construction stay recorded exclusions.
    _pull_args = (r"((" + _str_lit + r"|" + _path_list + r")"
                  r"(?:\s*,\s*(?:" + _str_lit
                  + r"|true|false|\{[^(){}]*\}))*)")
    entry_src = re.sub(
        r"\b_\s*\.\s*defer\s*\(\s*(" + _callee_expr
        + r")\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*delay\s*\(\s*(" + _callee_expr
        + r")\s*,\s*[^,()]+\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*wrap\s*\(\s*(" + _str_lit + r"|"
        + _path_list + r")\s*,\s*(" + _callee_expr
        + r")\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*times\s*\(\s*[^,()]+\s*,\s*\(?\s*("
        + _callee_expr + r")\s*\.\s*bind\s*\(\s*[^,()]+,\s*(("
        + _str_lit + r")(?:\s*,\s*(?:" + _str_lit
        + r"|true|false))*)\s*\)\s*\)?\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*partialRight\s*\(\s*(" + _callee_expr
        + r")\s*,\s*" + _pull_args + r"\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*(?:partial|partialRight)\s*\(\s*("
        + _callee_expr + r")\s*,\s*\[((?:\s*(?:"
        + _str_lit + r"|true|false|\{[^(){}]*\})\s*,?)+)\]"
        r"\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + m.group(2).strip().rstrip(",") + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*apply\s*\(\s*(" + _callee_expr
        + r")\s*,\s*\[((?:\s*(?:"
        + _str_lit + r"|true|false|\{[^(){}]*\})\s*,?)+)\]\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + m.group(2).strip().rstrip(",") + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*(?:tap|call)\s*\(\s*(" + _callee_expr
        + r")\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*applyTo\s*\(\s*(" + _str_lit + r"|"
        + _path_list + r")\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    # cluster78: R.bind(require, null, './x')() binds the
    # path itself; the extraction below would drop it.
    entry_src = re.sub(
        r"\bR\s*\.\s*bind\s*\(\s*(" + _callee_expr
        + r")\s*,\s*null\s*,\s*" + _pull_args
        + r"\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:R\s*\.\s*bind|_\s*\.\s*(?:ary|rearg|overArgs))"
        r"\s*\(\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)\s*(?=\()",
        _extracted, entry_src)
    entry_src = re.sub(
        r"(?:\bArray\s*\.\s*prototype|\[\s*\])\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\.\s*call\s*\(\s*"
        + _path_list + r"\s*,\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"(?:\bArray\s*\.\s*prototype|\[\s*\])\s*\.\s*"
        r"(?:find|findIndex|some|every|reduce|reduceRight)"
        r"\s*\.\s*call\s*\(\s*" + _path_list + r"\s*,\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1),
                                  first_only=True)
        if len(re.findall(_str_lit, m.group(1))) >= 2
        or "reduce" not in m.group(0)
        else m.group(0),
        entry_src)
    entry_src = re.sub(
        r"\bSet\s*\.\s*prototype\s*\.\s*forEach\s*\.\s*call"
        r"\s*\(\s*new\s+Set\s*\(\s*" + _path_list
        + r"\s*\)\s*,\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bMap\s*\.\s*prototype\s*\.\s*forEach\s*\.\s*call"
        r"\s*\(\s*new\s+Map\s*\(\s*\[((?:\s*\[\s*(?:"
        + _str_lit + r")\s*,\s*(?:" + _str_lit
        + r")\s*\]\s*,?)+)\]\s*\)\s*,\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        _map_for_each, entry_src)
    for _ in range(2):
        entry_src = re.sub(
            r"\b(" + _callee_expr + r")\s*\.\s*bind\s*\(\s*"
            r"[^,()]+\s*\)\s*(?=\.\s*bind\s*\()",
            r"\1", entry_src)
    entry_src = re.sub(
        r"\.\s*(?:once|on|addListener|prependOnceListener"
        r"|prependListener)\s*" + _bound_second,
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\.\s*on[\w$]+\s*=\s*\(?\s*(" + _callee_expr
        + r")\s*\.\s*bind\s*\(\s*[^,()]+,\s*((" + _str_lit
        + r")(?:\s*,\s*(?:" + _str_lit
        + r"|true|false))*)\s*\)\s*\)?",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:assign|assignIn|extend|defaults"
        r"|defaultsDeep|merge)\s*\(\s*(?:\{\s*\}\s*,\s*)?"
        r"\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)" + _tail_key, _keyed_extract,
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*pick\s*\(\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*,\s*['\"]([\w$]+)['\"]"
        r"\s*\)" + _tail_key,
        lambda m: "(" + m.group(2) + ")"
        if m.group(1) == m.group(3)
        and (m.group(4) or m.group(5)) == m.group(1)
        else m.group(0), entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*omit\s*\(\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")(?:\s*,\s*[\w$]+\s*:[^,{}]+)?"
        r"\s*\}\s*,\s*['\"]([\w$]+)['\"]\s*\)" + _tail_key,
        lambda m: "(" + m.group(2) + ")"
        if m.group(3) != m.group(1)
        and (m.group(4) or m.group(5)) == m.group(1)
        else m.group(0), entry_src)
    # cluster74: extraction one step further still read 0 -- a
    # lodash/ramda collection or wrapper combinator
    # (_.each/_.forEach/_.map(['./x'], require),
    # R.forEach/R.map(require, ['./x']), _.attempt(require,
    # './x'), _.flow([require])('./x'), _.throttle/_.debounce
    # (require, 0)('./x'), R.converge/R.useWith(require, [])
    # ('./x'), _.bindKey({r: require}, 'r', './x')(),
    # _.partial(require, _)('./x')), a residual array/Map/
    # entries iteration (['./x'].findLast/findLastIndex
    # (require), ['./x'].toReversed().forEach(require),
    # ['./x'].with(0, './x').forEach(require), Array.of
    # ('./x').forEach(require), Array.fromAsync(['./x'])
    # .then(a => a.forEach(require)), new Map([['k','./x']])
    # .values().forEach(require), Object.entries({x: './x'})
    # .forEach(([k, v]) => require(v)), for (const v of
    # ['./x']) require(v), Promise.all(['./x']).then(([v]) =>
    # require(v))), an observable/deferred subscription
    # (of('./x').subscribe(require), from(['./x']).subscribe
    # (require), $.Deferred().resolve('./x').done(require),
    # $.when('./x').done(require)), and a container/Proxy
    # extraction ([noop, require][1]('./x'), {a: noop,
    # b: require}.b('./x'), new Proxy(require, {}).call
    # (null, './x'), ({r: require}).r.call(null, './x')).
    # Normalise each to the tight callee form once, like
    # cluster54-73; lazy context, non-eager glob, a wrong
    # bindKey/container key and short-circuit iteration past
    # the first literal stay uncounted through the loops
    # below. Alias assignment, Function/eval construction
    # and a variable path list stay recorded exclusions.
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:each|forEach|map|filter|flatMap)\s*\(\s*"
        + _path_list + r"\s*,\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*,\s*" + _path_list + r"\s*\)",
        lambda m: _callback_calls(m.group(1), m.group(2)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*attempt\s*\(\s*(" + _callee_expr
        + r")\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:flow|flowRight)\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*\)\s*(?=\()",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\b(?:_\s*\.\s*(?:throttle|debounce)"
        r"|R\s*\.\s*(?:converge|useWith))\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)\s*(?=\()",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*bindKey\s*\(\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*,\s*['\"]([\w$]+)['\"]"
        r"(?:\s*,\s*(" + _str_lit + r"|" + _path_list
        + r"))?\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")(" + (m.group(4) or "")
        + ")" if m.group(1) == m.group(3) else m.group(0),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*partial\s*\(\s*(" + _callee_expr
        + r")\s*,\s*_\s*\)\s*(?=\()",
        _extracted, entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:findLast|findLastIndex)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1), True),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:toReversed|toSpliced\s*\([^()]*\))"
        r"\s*(?:\(\s*\))?\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*with\s*\(\s*\d+\s*,\s*("
        + _str_lit + r")\s*\)\s*\.\s*(?:forEach|map|filter"
        r"|flatMap)\s*\(\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(
            m.group(3),
            re.sub(_str_lit, m.group(2), m.group(1), count=1)
            if int(re.search(r"\.with\s*\(\s*(\d+)",
                             m.group(0)).group(1)) == 0
            else m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*of\s*\(((?:\s*(?:"
        + _str_lit + r")\s*,?)+)\)\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*fromAsync\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*then\s*\(\s*\(?\s*[\w$]+\s*\)?\s*=>\s*"
        r"[\w$]+\s*\.\s*(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Map\s*\(\s*\[((?:\s*\[\s*(?:"
        + _str_lit + r")\s*,\s*(?:"
        + _str_lit + r")\s*\]\s*,?)+)\]\s*\)\s*\.\s*values"
        r"\s*\(\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        _map_for_each, entry_src)
    entry_src = re.sub(
        r"\bObject\s*\.\s*entries\s*\(\s*\{((?:\s*[\w$]+\s*:\s*(?:"
        + _str_lit + r")\s*,?)+)\}\s*\)\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*\(\s*\[\s*[\w$]+"
        r"\s*,\s*([\w$]+)\s*\]\s*\)\s*=>\s*(" + _callee_expr
        + r")\s*\(\s*\2\s*\)\s*\)",
        lambda m: ";".join(
            "(" + m.group(3) + ")(" + lit + ")"
            for lit in re.findall(r":\s*(" + _str_lit + r")",
                                  m.group(1))),
        entry_src)
    entry_src = re.sub(
        r"\bfor\s*\(\s*(?:const|let|var)\s+([\w$]+)\s+of\s+"
        + _path_list + r"\s*\)\s*\{?\s*(" + _callee_expr
        + r")\s*\(\s*(?:\[\s*)?\1(?:\s*\])?\s*\)",
        lambda m: ";".join(
            "(" + m.group(3) + ")("
            + ("[" + lit + "]"
               if "[" in m.group(0).split(m.group(3))[-1] else lit)
            + ")"
            for lit in re.findall(_str_lit, m.group(2))),
        entry_src)
    def _promise_all_body(m):
        lits = re.findall(_str_lit, m.group(1))
        vars_ = re.findall(r"[\w$]+", m.group(2))
        body = m.group(3) or m.group(4) or ""
        out = []
        for var, lit in zip(vars_, lits):
            cm = re.search(
                r"([\w$.]+)\s*\(\s*(\[\s*)?" + var
                + r"(\s*\])?\s*\)", body)
            if cm:
                arg = "[" + lit + "]" if cm.group(2) else lit
                out.append("(" + cm.group(1) + ")(" + arg + ")")
        return ";".join(out) or m.group(0)

    entry_src = re.sub(
        r"\bPromise\s*\.\s*all\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*then\s*\(\s*\(\s*\["
        r"((?:\s*[\w$]+\s*,?)+)\]\s*\)\s*=>\s*"
        r"(?:\{([^{}]+)\}|([\w$.]+\s*\([^()]*\)))\s*\)",
        _promise_all_body, entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:"
        + _str_lit + r")\s*,?)+)\)\s*\.\s*subscribe\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bfrom\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*subscribe\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\$\s*\.\s*(?:Deferred\s*\(\s*\)\s*\.\s*resolve"
        r"|when)\s*\(\s*(" + _str_lit + r"|" + _path_list
        + r")\s*\)\s*\.\s*(?:done|then)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\[\s*[\w$]+\s*,\s*(" + _callee_expr
        + r")\s*\]\s*\[\s*1\s*\]",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\(\s*\{(?:\s*[\w$]+\s*:\s*[\w$]+\s*,)?\s*([\w$]+)"
        r"\s*:\s*(" + _callee_expr + r")\s*\}\s*\)" + _tail_key,
        _keyed_extract, entry_src)
    entry_src = re.sub(
        r"\(\s*(" + _callee_expr + r")\s*\)\s*\.\s*call"
        r"\s*\(\s*[^,()]+\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*(" + _callee_expr + r")\s*\)\s*\.\s*apply"
        r"\s*\(\s*[^,()]+\s*,\s*\[((?:\s*(?:"
        + _str_lit + r"|" + _path_list
        + r"|true|false|\{[^(){}]*\})\s*,?)+)\]\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + m.group(2).strip().rstrip(",") + ")",
        entry_src)
    entry_src = re.sub(
        r"\(\s*(" + _callee_expr + r")\s*\)\s*\.\s*bind"
        r"\s*\(\s*[^,()]+\s*,\s*" + _pull_args
        + r"\s*\)\s*\(\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    # cluster75: extraction one step further still read 0 -- a
    # lodash/ramda residual combinator (_.constant/R.always
    # (require)()('./x'), _.invoke({r: require}, 'r', './x'),
    # _.invokeMap([require], 'call', null, './x'),
    # _.over/_.overEvery/_.overSome/R.juxt/R.allPass/R.anyPass
    # ([require])('./x')), a Promise rejection handler
    # (Promise.reject('./x').catch(require), .then(null,
    # require)), an observable residual (new BehaviorSubject
    # ('./x').subscribe(require), of/from(...).subscribe
    # ({next: require}), of/from(require).subscribe
    # (r => r('./x')), source.subscribe(require.bind(null,
    # './x')), new Observable(s => s.next('./x')).subscribe
    # (require), throwError(() => './x').subscribe({error:
    # require}), of('./x').pipe().subscribe(require)), a
    # residual path iteration ('./a,./b'.split(',')
    # .forEach(require), [['./x']].flat().forEach(require),
    # Array.from(['./x']).forEach(require)), and a residual
    # extraction (async function g(){ return require }
    # g().then(r => r('./x')), String.prototype.replace.call
    # ('./x', /.*/, require), R.prop/R.path keyed extraction).
    # Normalise each to the tight callee form once, like
    # cluster54-74; a lazy context / non-eager glob, a wrong
    # invoke/prop/path key, a resolved-promise catch and an
    # observer handler on the wrong channel stay uncounted
    # through the loops below. Alias assignment, Function/eval
    # construction and a variable path list stay recorded
    # exclusions.
    entry_src = re.sub(
        r"\b(?:_\s*\.\s*constant|R\s*\.\s*always)\s*\(\s*("
        + _callee_expr + r")\s*\)\s*\(\s*\)",
        _extracted, entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*invoke\s*\(\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*,\s*['\"]([\w$]+)['\"]"
        r"\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(4) + ")"
        if m.group(1) == m.group(3) else m.group(0),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*invokeMap\s*\(\s*\[\s*("
        + _callee_expr + r")\s*\]\s*,\s*['\"]call['\"]"
        r"\s*,\s*[^,()]+\s*,\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:_\s*\.\s*(?:over|overEvery|overSome)"
        r"|R\s*\.\s*(?:juxt|allPass|anyPass))\s*\(\s*\[\s*("
        + _callee_expr + r")(?:\s*,\s*(" + _callee_expr
        + r"))?\s*\]\s*\)\s*\(\s*" + _pull_args + r"\s*\)",
        lambda m: ";".join(
            "(" + c + ")(" + m.group(3) + ")"
            for c in (m.group(1), m.group(2)) if c),
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*reject\s*\(\s*(" + _str_lit
        + r"|" + _path_list + r")\s*\)\s*\.\s*(?:catch\s*\(\s*("
        + _callee_expr + r")|then\s*\(\s*null\s*,\s*("
        + _callee_expr + r"))\s*\)",
        lambda m: "(" + (m.group(3) or m.group(4)) + ")("
        + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+BehaviorSubject\s*\(\s*(" + _str_lit
        + r"|" + _path_list + r")\s*\)\s*\.\s*subscribe\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:"
        + _str_lit + r")\s*,?)+)\)\s*\.\s*subscribe\s*\(\s*"
        r"\{\s*next\s*:\s*(" + _callee_expr + r")\s*\}\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bfrom\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*subscribe\s*\(\s*\{\s*next\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b(?:of|from)\s*\(\s*(?:\[\s*)?(" + _callee_expr
        + r")\s*(?:\]\s*)?\)\s*\.\s*subscribe\s*\(\s*"
        r"(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>\s*(?:\2|\3)"
        r"\s*\(((?:[^()]|\([^()]*\))*)\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(4) + ")",
        entry_src)
    entry_src = re.sub(
        r"\.\s*subscribe\s*\(\s*(" + _callee_expr
        + r")\s*\.\s*bind\s*\(\s*[^,()]+\s*,\s*"
        + _pull_args + r"\s*\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Observable\s*\(\s*(?:\(\s*[\w$]+\s*\)"
        r"|[\w$]+)\s*=>\s*\{?\s*((?:[\w$]+\s*\.\s*next\s*\(\s*(?:"
        + _str_lit + r")\s*\)\s*;?\s*)+)\}?\s*\)\s*\.\s*"
        r"subscribe\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bthrowError\s*\(\s*\(\s*\)\s*=>\s*(" + _str_lit
        + r"|" + _path_list + r")\s*\)\s*\.\s*subscribe\s*\(\s*"
        r"\{\s*error\s*:\s*(" + _callee_expr + r")\s*\}\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:"
        + _str_lit + r")\s*,?)+)\)\s*\.\s*pipe\s*\(\s*\)"
        r"\s*\.\s*subscribe\s*\(\s*(" + _callee_expr
        + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    def _split_calls(m):
        if not m.group(2):
            return m.group(0)
        body = m.group(1)[1:-1]
        return ";".join(
            "(" + m.group(3) + ")('" + part + "')"
            for part in body.split(m.group(2)) if part)

    entry_src = re.sub(
        "(" + _str_lit + r")\s*\.\s*split\s*\(\s*"
        r"['\"]([^'\"]*)['\"]\s*\)\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        _split_calls, entry_src)
    entry_src = re.sub(
        r"\[((?:\s*" + _path_list + r"\s*,?)+)\]\s*\.\s*flat"
        r"\s*\(\s*(?:1)?\s*\)\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*flat\s*\(\s*(?:1)?\s*\)"
        r"\s*\.\s*(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bArray\s*\.\s*from\s*\(\s*(?:" + _path_list
        + r"|new\s+Set\s*\(\s*" + _path_list
        + r"\s*\))\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(
            m.group(3), m.group(1) or m.group(2)),
        entry_src)
    entry_src = re.sub(
        r"\basync\s+function\s+([\w$]+)\s*\(\s*\)\s*\{"
        r"\s*return\s+(" + _callee_expr + r")\s*;?\s*\}\s*\1"
        r"\s*\(\s*\)\s*\.\s*then\s*\(\s*"
        r"(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>\s*(?:\3|\4)"
        r"\s*\(((?:[^()]|\([^()]*\))*)\)\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(5) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bString\s*\.\s*prototype\s*\.\s*"
        r"(?:replace|replaceAll)\s*\.\s*call\s*\(\s*("
        + _str_lit + r")\s*,\s*/[^/]*/[a-z]*\s*,\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*prop\s*\(\s*['\"]([\w$]+)['\"]\s*,"
        r"\s*\{\s*([\w$]+)\s*:\s*(" + _callee_expr
        + r")\s*\}\s*\)",
        lambda m: "(" + m.group(3) + ")"
        if m.group(1) == m.group(2) else m.group(0),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*path\s*\(\s*\[\s*['\"]([\w$]+)['\"]"
        r"\s*,\s*['\"]([\w$]+)['\"]\s*\]\s*,\s*\{\s*"
        r"([\w$]+)\s*:\s*\{\s*([\w$]+)\s*:\s*("
        + _callee_expr + r")\s*\}\s*\}\s*\)",
        lambda m: "(" + m.group(5) + ")"
        if m.group(1) == m.group(3) and m.group(2) == m.group(4)
        else m.group(0),
        entry_src)
    # cluster76: delivery one step further still read 0 -- a
    # Promise.race/any over resolved literals handed to a
    # callee (only the first settled literal pulls, like the
    # short-circuit iteration precedent), a Bluebird/async
    # collection (Promise.map/each, async.map/each and the
    # Series/Limit spellings), an RxJS pipe operator
    # (of/from(...).pipe(map/tap/mergeMap/...(require))
    # .subscribe(); no subscribe stays lazy), a Proxy apply
    # trap (new Proxy(require, {apply: ...})('./x')), a
    # generator yielding literals iterated by spread or
    # Array.from, a lodash tap/chain (_.tap('./x', require),
    # _.chain(['./x']).forEach(require).value()), an identity
    # arrow callback (['./x'].forEach(p => require(p)),
    # of/from(...).subscribe(p => require(p)),
    # Promise.resolve('./x').then(p => require(p))), and an
    # iterator/copy residual (['./x'].values(),
    # Iterator.from(['./x']), slice/concat/identity-map
    # copies, for await over a literal list). Normalise each
    # to the tight callee form once, like cluster54-75; a
    # lazy context / non-eager glob stays uncounted through
    # the loops below. Alias assignment, Function/eval
    # construction, a variable path list, Promise.reduce/
    # props, async.waterfall/series callback-value chains,
    # an unsubscribed pipe and an arrow-form pipe operator
    # stay recorded exclusions.
    def _race_first(m):
        first = re.search(
            r"Promise\s*\.\s*resolve\s*\(\s*"
            r"(\[(?:\s*(?:" + _str_lit + r")\s*,?)+\]|"
            + _str_lit + r")", m.group(1))
        if not first:
            return m.group(0)
        return "(" + m.group(3) + ")(" + first.group(1) + ")"

    entry_src = re.sub(
        r"\bPromise\s*\.\s*(?:race|any)\s*\(\s*\[((?:\s*"
        r"Promise\s*\.\s*resolve\s*\(\s*(?:"
        + _str_lit + r"|" + _path_list + r")\s*\)\s*,?)+)\]"
        r"\s*\)\s*\.\s*then\s*\(\s*(" + _callee_expr
        + r")\s*\)",
        _race_first, entry_src)
    entry_src = re.sub(
        r"\b(?:Promise|async)\s*\.\s*(?:map|each|filter|concat"
        r"|mapSeries|eachSeries)\s*\(\s*" + _path_list
        + r"\s*,\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\basync\s*\.\s*(?:mapLimit|eachLimit)\s*\(\s*"
        + _path_list + r"\s*,\s*[^,()]+,\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:" + _str_lit + r")\s*,?)+)\)"
        r"\s*\.\s*pipe\s*\(\s*(?:map|tap|filter|mergeMap"
        r"|switchMap|concatMap|exhaustMap)\s*\(\s*("
        + _callee_expr + r")\s*\)\s*\)\s*\.\s*subscribe"
        r"\s*\(\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bfrom\s*\(\s*" + _path_list + r"\s*\)\s*\.\s*pipe"
        r"\s*\(\s*(?:map|tap|filter|mergeMap|switchMap"
        r"|concatMap|exhaustMap)\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\)\s*\.\s*subscribe\s*\(\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(\s*" + _path_list + r"\s*\)\s*\.\s*pipe"
        r"\s*\(\s*(?:map|tap|filter|mergeMap|switchMap"
        r"|concatMap|exhaustMap)\s*\(\s*(" + _callee_expr
        + r")\s*\)\s*\)\s*\.\s*subscribe\s*\(\s*\)",
        lambda m: "(" + m.group(2) + ")([" + m.group(1) + "])",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Proxy\s*\(\s*(" + _callee_expr + r")\s*,"
        r"\s*\{\s*apply\s*:[^{}]*\}\s*\)\s*\(\s*"
        + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    def _generator_calls(m):
        out = []
        for lit in re.findall(
                r"yield(?!\*)\s*(" + _str_lit + r")", m.group(2)):
            out.append("(" + m.group(3) + ")(" + lit + ")")
        for body in re.findall(
                r"yield\*\s*\[((?:\s*(?:" + _str_lit
                + r")\s*,?)+)\]", m.group(2)):
            out.extend(
                "(" + m.group(3) + ")(" + lit + ")"
                for lit in re.findall(_str_lit, body))
        for body in re.findall(
                r"yield(?!\*)\s*\[((?:\s*(?:" + _str_lit
                + r")\s*,?)+)\]", m.group(2)):
            out.append(
                "(" + m.group(3) + ")([" + body.strip() + "])")
        return ";".join(out) or m.group(0)

    entry_src = re.sub(
        r"\bfunction\s*\*\s*([\w$]+)\s*\(\s*\)\s*\{"
        r"([^{}]+)\}\s*(?:\[\s*\.\.\.\s*\1\s*\(\s*\)"
        r"\s*\]|Array\s*\.\s*from\s*\(\s*\1\s*\(\s*\)"
        r"\s*\))\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        _generator_calls, entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*tap\s*\(\s*(" + _str_lit + r"|"
        + _path_list + r")\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*chain\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*\)\s*\.\s*value"
        r"\s*\(\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>"
        r"\s*\{?\s*(?:return\s+)?(" + _callee_expr + r")\s*\("
        r"\s*(\[\s*)?(?:\2|\3)(\s*\])?\s*\)\s*;?\s*\}?"
        r"\s*\)",
        lambda m: ";".join(
            "(" + m.group(4) + ")("
            + ("[" + lit + "]" if m.group(5) else lit) + ")"
            for lit in re.findall(_str_lit, m.group(1))),
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:" + _str_lit + r")\s*,?)+)\)"
        r"\s*\.\s*subscribe\s*\(\s*(?:\(\s*([\w$]+)\s*\)"
        r"|([\w$]+))\s*=>\s*\{?\s*(?:return\s+)?("
        + _callee_expr + r")\s*\(\s*(?:\2|\3)\s*\)\s*;?"
        r"\s*\}?\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bfrom\s*\(\s*" + _path_list + r"\s*\)\s*\.\s*"
        r"subscribe\s*\(\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))"
        r"\s*=>\s*\{?\s*(?:return\s+)?(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3)\s*\)\s*;?\s*\}?\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _str_lit
        + r")\s*\)\s*\.\s*then\s*\(\s*(?:\(\s*([\w$]+)"
        r"\s*\)|([\w$]+))\s*=>\s*\{?\s*(?:return\s+)?("
        + _callee_expr + r")\s*\(\s*(?:\2|\3)\s*\)\s*;?"
        r"\s*\}?\s*\)",
        lambda m: "(" + m.group(4) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:values\s*\(\s*\)|slice"
        r"\s*\(\s*(?:\d+\s*)?\)|concat\s*\(\s*(?:"
        + _path_list + r")?\s*\)|filter\s*\(\s*\(\s*\)\s*=>"
        r"\s*true\s*\))\s*\.\s*(?:forEach|map|filter"
        r"|flatMap)\s*\(\s*(" + _callee_expr
        + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(
            m.group(3), m.group(1) + " " + (m.group(2) or "")),
        entry_src)
    entry_src = re.sub(
        r"\bIterator\s*\.\s*from\s*\(\s*" + _path_list
        + r"\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:map\s*\(\s*(?:\(\s*"
        r"([\w$]+)\s*\)|([\w$]+))\s*=>\s*(?:\2|\3)\s*\)"
        r"|flatMap\s*\(\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))"
        r"\s*=>\s*(?:\[\s*)?(?:\4|\5)(?:\s*\])?\s*\))\s*\.\s*"
        r"(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(6), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bfor\s+await\s*\(\s*(?:const|let|var)\s+([\w$]+)"
        r"\s+of\s+" + _path_list + r"\s*\)\s*\{?\s*("
        + _callee_expr + r")\s*\(\s*\1\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(2)),
        entry_src)
    # cluster77: delivery one step further still read 0 -- a
    # Bluebird Promise.delay handing a literal to a callee, an
    # RxJS creation combinator (forkJoin/combineLatest/zip/
    # merge/concat/defer(...).subscribe(require),
    # firstValueFrom/lastValueFrom(of('./x')).then(require)),
    # a Bacon/Kefir/xstream stream (Bacon.once('./x')
    # .onValue(require), Kefir.constant, xs.of(...)
    # .addListener({next: require})), a pMap / object
    # iteration (pMap(['./x'], require), _.forIn/forOwn/
    # mapValues({a: './x'}, require), R.forEachObjIndexed,
    # _.eachRight), an identity-callback residual (reduce/
    # some/every/find arrows, function/async identity
    # callbacks, entries() destructuring, toSorted copies), a
    # scheduler nested inside an identity callback
    # (['./x'].forEach(p => { setTimeout(() => require(p)) })),
    # and a literal argument behind a transform
    # (require(String.raw`./x`), structuredClone, a JSON
    # round-trip, decodeURIComponent, URLSearchParams.get, an
    # object-literal extraction {p: './x'}.p, a generator
    # next().value, R.tryCatch(require, h)('./x')).
    # Normalise each to the tight callee form once, like
    # cluster54-76; a lazy context / non-eager glob stays
    # uncounted through the loops below. Alias assignment,
    # Function/eval construction, a variable path list, a
    # dynamic import() / System.import lazy load, a
    # localStorage round-trip and require.ensure async chunks
    # stay recorded exclusions.
    entry_src = re.sub(
        r"\bPromise\s*\.\s*delay\s*\(\s*[^,()]+,\s*("
        + _str_lit + r")\s*\)\s*\.\s*then\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:forkJoin|combineLatest|zip|merge|concat)\s*\("
        r"\s*\[?((?:\s*(?:of|from)\s*\([^()]*\)\s*,?)+)"
        r"\]?\s*\)\s*\.\s*subscribe\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bdefer\s*\(\s*\(\s*\)\s*=>\s*of\s*\("
        r"((?:\s*(?:" + _str_lit + r")\s*,?)+)\)\s*\)"
        r"\s*\.\s*subscribe\s*\(\s*(" + _callee_expr
        + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b(?:firstValueFrom|lastValueFrom)\s*\(\s*of\s*\("
        r"\s*(" + _str_lit + r")\s*\)\s*\)\s*\.\s*then"
        r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(2) + ")(" + m.group(1) + ")",
        entry_src)

    def _value_from_list(m):
        lits = re.findall(_str_lit, m.group(2))
        lit = lits[0] if m.group(1) == "firstValueFrom" \
            else lits[-1]
        return "(" + m.group(3) + ")(" + lit + ")"

    entry_src = re.sub(
        r"\b(firstValueFrom|lastValueFrom)\s*\(\s*from\s*\("
        r"\s*" + _path_list + r"\s*\)\s*\)\s*\.\s*then"
        r"\s*\(\s*(" + _callee_expr + r")\s*\)",
        _value_from_list, entry_src)
    entry_src = re.sub(
        r"\b(?:Bacon\s*\.\s*(?:once|fromArray)"
        r"|Kefir\s*\.\s*(?:constant|fromArray))\s*\(\s*"
        r"(" + _str_lit + r"|" + _path_list + r")\s*\)"
        r"\s*\.\s*onValue\s*\(\s*(" + _callee_expr
        + r")\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bxs\s*\.\s*(?:of|fromArray)\s*\(\s*("
        + _str_lit + r"|" + _path_list + r")\s*\)\s*\.\s*"
        r"addListener\s*\(\s*\{\s*next\s*:\s*("
        + _callee_expr + r")\s*\}\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bpMap\s*\(\s*" + _path_list + r"\s*,\s*("
        + _callee_expr + r")\s*(?:,[^{}]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    _obj_lits = (r"\{((?:\s*[\w$]+\s*:\s*(?:"
                 + _str_lit + r")\s*,?)+)\}")
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:forIn|forOwn|mapValues)\s*\(\s*"
        + _obj_lits + r"\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*(?:forEachObjIndexed|mapObjIndexed)"
        r"\s*\(\s*(" + _callee_expr + r")\s*,\s*"
        + _obj_lits + r"\s*\)",
        lambda m: _callback_calls(m.group(1), m.group(2)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*eachRight\s*\(\s*" + _path_list
        + r"\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:reduce|reduceRight)\s*\("
        r"\s*(?:\(\s*[\w$]+\s*,\s*([\w$]+)\s*\)"
        r"|[\w$]+\s*,\s*([\w$]+))\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"(?:\2|\3)\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:some|every|find|findLast)"
        r"\s*\(\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>"
        r"\s*\{?\s*(?:return\s+)?(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3)\s*\)",
        lambda m: _callback_calls(
            m.group(4), m.group(1), first_only=True),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(?:async\s+)?(?:function\s*\(\s*"
        r"([\w$]+)\s*\)\s*\{\s*(?:return\s+)?"
        r"|(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>\s*"
        r"\{?\s*(?:return\s+)?)(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3|\4)\s*\)",
        lambda m: _callback_calls(m.group(5), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*entries\s*\(\s*\)\s*\.\s*"
        r"(?:forEach|map)\s*\(\s*\(\s*\[\s*[\w$]+\s*,"
        r"\s*([\w$]+)\s*\]\s*\)\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"\2\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*toSorted\s*\([^()]*\)"
        r"\s*\.\s*(?:forEach|map|filter|flatMap)\s*\(\s*("
        + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:forEach|map)\s*\(\s*"
        r"(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>\s*\{?\s*"
        r"(?:setTimeout|setImmediate|queueMicrotask"
        r"|requestAnimationFrame|process\s*\.\s*nextTick)"
        r"\s*\(\s*\(\s*\)\s*=>\s*(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3)\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*resolve\s*\(\s*(" + _str_lit
        + r")\s*\)\s*\.\s*then\s*\(\s*(?:\(\s*"
        r"([\w$]+)\s*\)|([\w$]+))\s*=>\s*\{?\s*"
        r"(?:setTimeout|setImmediate|queueMicrotask"
        r"|requestAnimationFrame|process\s*\.\s*nextTick)"
        r"\s*\(\s*\(\s*\)\s*=>\s*(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3)\s*\)",
        lambda m: "(" + m.group(4) + ")(" + m.group(1) + ")",
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*String\s*\.\s*raw"
        r"\s*`([^`$]+)`\s*\)",
        lambda m: "(" + m.group(1) + ")('" + m.group(2) + "')",
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*(?:structuredClone"
        r"\s*\(\s*(" + _str_lit + r")\s*\)"
        r"|JSON\s*\.\s*parse\s*\(\s*JSON\s*\.\s*stringify"
        r"\s*\(\s*(" + _str_lit + r")\s*\)\s*\))\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + (m.group(2) or m.group(3)) + ")",
        entry_src)

    def _decoded_arg(m):
        try:
            value = unquote_to_bytes(
                _decode_quoted(m.group(2)[1:-1])).decode()
        except Exception:
            return m.group(0)
        return "(" + m.group(1) + ")('" + value + "')"

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*(?:decodeURIComponent"
        r"|decodeURI|unescape)\s*\(\s*(" + _str_lit
        + r")\s*\)\s*\)",
        _decoded_arg, entry_src)

    def _params_arg(m):
        query = _decode_quoted(m.group(2)[1:-1])
        for pair in query.split("&"):
            key, _, value = pair.partition("=")
            if key == m.group(3):
                return "(" + m.group(1) + ")('" \
                    + unquote_to_bytes(value).decode() + "')"
        return m.group(0)

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*new\s+"
        r"URLSearchParams\s*\(\s*(" + _str_lit
        + r")\s*\)\s*\.\s*get\s*\(\s*['\"]([\w$-]+)"
        r"['\"]\s*\)\s*\)",
        _params_arg, entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*\{\s*([\w$]+)"
        r"\s*:\s*(" + _str_lit + r")\s*\}\s*(?:\.\s*"
        r"([\w$]+)|\[\s*['\"]([\w$]+)['\"]\s*\])\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(3) + ")"
        if m.group(2) == (m.group(4) or m.group(5))
        else m.group(0),
        entry_src)
    entry_src = re.sub(
        r"\bfunction\s*\*\s*([\w$]+)\s*\(\s*\)\s*\{"
        r"\s*yield\s+(" + _str_lit + r")\s*;?\s*\}\s*("
        + _callee_expr + r")\s*\(\s*\1\s*\(\s*\)\s*\.\s*"
        r"next\s*\(\s*\)\s*\.\s*value\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*tryCatch\s*\(\s*(" + _callee_expr
        + r")\s*,\s*[^()]*\([^()]*\)\s*=>\s*\{?[^}]*\}?"
        r"\s*\)\s*\(\s*" + _pull_args + r"\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*reduce\s*\(\s*" + _path_list
        + r"\s*,\s*\(\s*[\w$]+\s*,\s*([\w$]+)\s*\)"
        r"\s*=>\s*\{?\s*(?:return\s+)?(" + _callee_expr
        + r")\s*\(\s*\2\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*reduce\s*\(\s*\(\s*[\w$]+\s*,"
        r"\s*([\w$]+)\s*\)\s*=>\s*\{?\s*(?:return\s+)?("
        + _callee_expr + r")\s*\(\s*\1\s*\)\s*,\s*"
        r"[^,()]+,\s*" + _path_list + r"\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(3)),
        entry_src)
    entry_src = re.sub(
        r"\bof\s*\(((?:\s*(?:" + _str_lit + r")\s*,?)+)\)"
        r"\s*\.\s*subscribe\s*\(\s*(?:\(\s*([\w$]+)"
        r"\s*\)|([\w$]+))\s*=>\s*\{?\s*(?:setTimeout"
        r"|setImmediate|queueMicrotask|requestAnimationFrame"
        r"|process\s*\.\s*nextTick)\s*\(\s*\(\s*\)"
        r"\s*=>\s*(" + _callee_expr + r")\s*\(\s*"
        r"(?:\2|\3)\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    # cluster78: delivery one step further still read 0 -- an
    # async producer handing a literal to a callee (an async
    # IIFE / named / const-arrow returning './x' then
    # .then(require), require(await Promise.resolve('./x')),
    # a two-parameter or block Promise executor, Promise.all
    # destructured and allSettled r.value forms, an async
    # generator drained by for await), a lodash/Ramda keying
    # or predicate collection (_.sortBy/uniqBy/countBy/keyBy/
    # find/some/every/reject/partition/groupBy/orderBy/
    # differenceBy/reduceRight/transform, R.sortBy/groupBy/
    # partition/reject/uniqBy/chain, identity-arrow
    # _.mapValues / R.mapObjIndexed, a sort comparator
    # arrow), a values extraction (_.values/R.values/
    # _.toArray(...).forEach(require), Object.values({...})[0]
    # inside a callee), a literal argument behind a transform
    # (String('./x'), encodeURI/encodeURIComponent,
    # atob(btoa('./x')), JSON.parse('"./x"'),
    # String.fromCharCode/fromCodePoint, _.toString/
    # R.toString, Buffer.from(...).toString(),
    # new URL(...).pathname/href, TextDecoder over a
    # Uint8Array), an identity callback transforming its
    # parameter (p => require(p.trim()), String(p), p + ''),
    # and R.bind(require, null, './x')(). Normalise each to
    # the tight callee form once, like cluster54-77; a lazy
    # context / non-eager glob stays uncounted through the
    # loops below. Alias assignment, Function/eval
    # construction, a variable path list, a dynamic import()
    # / System.import lazy load, a localStorage round-trip
    # and require.ensure async chunks stay recorded
    # exclusions.
    entry_src = re.sub(
        r"\(\s*async\s*(?:\(\s*\)\s*=>\s*(" + _str_lit
        + r")|function\s*\(\s*\)\s*\{\s*return\s+("
        + _str_lit + r")\s*;?\s*\})\s*\)\s*\(\s*\)"
        r"\s*\.\s*then\s*\(\s*(" + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")("
        + (m.group(1) or m.group(2)) + ")",
        entry_src)
    entry_src = re.sub(
        r"\basync\s+function\s+([\w$]+)\s*\(\s*\)\s*\{"
        r"\s*return\s+(" + _str_lit + r")\s*;?\s*\}\s*"
        r"\1\s*\(\s*\)\s*\.\s*then\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b(?:const|let|var)\s+([\w$]+)\s*=\s*async\s*"
        r"\(\s*\)\s*=>\s*(" + _str_lit + r")\s*;?\s*"
        r"\1\s*\(\s*\)\s*\.\s*then\s*\(\s*("
        + _callee_expr + r")\s*\)",
        lambda m: "(" + m.group(3) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*await\s+"
        r"(?:Promise\s*\.\s*resolve\s*\(\s*(" + _str_lit
        + r")\s*\)|\(\s*async\s*\(\s*\)\s*=>\s*("
        + _str_lit + r")\s*\)\s*\(\s*\)"
        r"|(?:firstValueFrom|lastValueFrom)\s*\(\s*of\s*"
        r"\(\s*(" + _str_lit + r")\s*\)\s*\))\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + (m.group(2) or m.group(3) or m.group(4)) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bnew\s+Promise\s*\(\s*(?:\(\s*([\w$]+)"
        r"(?:\s*,\s*[\w$]+)?\s*\)|([\w$]+))\s*=>\s*"
        r"\{?\s*(?:\1|\2)\s*\(\s*(" + _str_lit + r")"
        r"\s*\)\s*;?\s*\}?\s*\)\s*\.\s*then\s*\(\s*"
        r"(?:(" + _callee_expr + r")\s*\)|(?:\(\s*"
        r"([\w$]+)\s*\)|([\w$]+))\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"(?:\5|\6)\s*\))",
        lambda m: "(" + (m.group(4) or m.group(7)) + ")("
        + m.group(3) + ")",
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*all\s*\(\s*\[((?:\s*Promise"
        r"\s*\.\s*resolve\s*\(\s*(?:" + _str_lit
        + r")\s*\)\s*,?)+)\]\s*\)\s*\.\s*then\s*\(\s*"
        r"\(\s*\[([^\]]*)\]\s*\)\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bPromise\s*\.\s*allSettled\s*\(\s*\[((?:\s*"
        r"Promise\s*\.\s*resolve\s*\(\s*(?:" + _str_lit
        + r")\s*\)\s*,?)+)\]\s*\)\s*\.\s*then\s*\(\s*"
        r"\(\s*\[([^\]]*)\]\s*\)\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"[\w$]+\s*\.\s*value\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\basync\s+function\s*\*\s*([\w$]+)\s*\(\s*\)"
        r"\s*\{\s*yield\s+(" + _str_lit + r")\s*;?\s*\}"
        r"\s*for\s+await\s*\(\s*(?:const|let|var)\s+"
        r"([\w$]+)\s+of\s+\1\s*\(\s*\)\s*\)\s*\{?\s*("
        + _callee_expr + r")\s*\(\s*\3\s*\)",
        lambda m: "(" + m.group(4) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(find|some)\s*\(\s*" + _path_list
        + r"\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(
            m.group(3), m.group(2), first_only=True),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:sortBy|uniqBy|countBy|keyBy|every"
        r"|reject|partition|groupBy)\s*\(\s*" + _path_list
        + r"\s*,\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*orderBy\s*\(\s*" + _path_list
        + r"\s*,\s*\[\s*(" + _callee_expr + r")\s*\]"
        r"(?:\s*,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:differenceBy|intersectionBy"
        r"|unionBy|xorBy)\s*\(\s*" + _path_list
        + r"\s*,\s*(?:\[\s*\]|" + _path_list + r")\s*,"
        r"\s*(" + _callee_expr + r")\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*(?:reduceRight|transform)\s*\(\s*"
        + _path_list + r"\s*,\s*\(\s*[\w$]+\s*,"
        r"\s*([\w$]+)\s*\)\s*=>\s*\{?\s*(?:return\s+)?("
        + _callee_expr + r")\s*\(\s*\2\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*mapValues\s*\(\s*" + _obj_lits
        + r"\s*,\s*(?:\(\s*([\w$]+)\s*\)|([\w$]+))"
        r"\s*=>\s*\{?\s*(?:return\s+)?(" + _callee_expr
        + r")\s*\(\s*(?:\2|\3)\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*mapObjIndexed\s*\(\s*"
        r"(?:\(\s*([\w$]+)\s*\)|([\w$]+))\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"(?:\1|\2)\s*\)\s*,\s*" + _obj_lits + r"\s*\)",
        lambda m: _callback_calls(m.group(3), m.group(4)),
        entry_src)
    entry_src = re.sub(
        r"\bR\s*\.\s*(?:sortBy|groupBy|partition|reject"
        r"|uniqBy|chain)\s*\(\s*(" + _callee_expr
        + r")\s*,\s*" + _path_list + r"\s*\)",
        lambda m: _callback_calls(m.group(1), m.group(2)),
        entry_src)

    def _sort_comparator(m):
        lits = re.findall(_str_lit, m.group(1))
        if len(lits) < 2:
            return m.group(0)
        return _callback_calls(m.group(3), m.group(1))

    entry_src = re.sub(
        _path_list + r"\s*\.\s*sort\s*\(\s*\(\s*"
        r"([\w$]+)\s*,\s*[\w$]+\s*\)\s*=>\s*\{?\s*"
        r"(?:return\s+)?(" + _callee_expr + r")\s*\(\s*"
        r"\2\s*\)",
        _sort_comparator, entry_src)
    entry_src = re.sub(
        r"\b(?:_|R)\s*\.\s*values\s*\(\s*" + _obj_lits
        + r"\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"\b_\s*\.\s*toArray\s*\(\s*" + _obj_lits
        + r"\s*\)\s*\.\s*(?:forEach|map|filter|flatMap)"
        r"\s*\(\s*(" + _callee_expr + r")\s*(?:,[^()]*)?\)",
        lambda m: _callback_calls(m.group(2), m.group(1)),
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*(?:Object|_|R)"
        r"\s*\.\s*values\s*\(\s*" + _obj_lits
        + r"\s*\)\s*\[\s*0\s*\]\s*\)",
        lambda m: "(" + m.group(1) + ")("
        + re.findall(_str_lit, m.group(2))[0] + ")",
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*(?:String"
        r"|encodeURI|encodeURIComponent|(?:_|R)\s*\.\s*"
        r"toString)\s*\(\s*(" + _str_lit + r")\s*\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*atob\s*\(\s*"
        r"btoa\s*\(\s*(" + _str_lit + r")\s*\)\s*\)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)

    def _atob_arg(m):
        try:
            body = _decode_quoted(m.group(2)[1:-1])
            pad = "=" * (-len(body) % 4)
            value = base64.b64decode(body + pad).decode()
        except Exception:
            return m.group(0)
        return "(" + m.group(1) + ")('" + value + "')"

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*atob\s*\(\s*("
        + _str_lit + r")\s*\)\s*\)",
        _atob_arg, entry_src)

    def _json_parse_arg(m):
        inner = _decode_quoted(m.group(2)[1:-1]).strip()
        if len(inner) >= 2 and inner[0] == inner[-1] \
                and inner[0] in "\"'":
            return "(" + m.group(1) + ")('" + inner[1:-1] + "')"
        return m.group(0)

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*JSON\s*\.\s*parse"
        r"\s*\(\s*(" + _str_lit + r")\s*\)\s*\)",
        _json_parse_arg, entry_src)

    def _char_code_arg(m):
        try:
            value = "".join(chr(int(n)) for n in
                            re.findall(r"\d+", m.group(2)))
        except (ValueError, OverflowError):
            return m.group(0)
        return "(" + m.group(1) + ")('" + value + "')"

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*String\s*\.\s*"
        r"from(?:CharCode|CodePoint)\s*\(([\d\s,]+)\)"
        r"\s*\)",
        _char_code_arg, entry_src)

    def _buffer_arg(m):
        body = _decode_quoted(m.group(2)[1:-1])
        if m.group(3) and "base64" in m.group(3):
            try:
                pad = "=" * (-len(body) % 4)
                body = base64.b64decode(body + pad).decode()
            except Exception:
                return m.group(0)
        return "(" + m.group(1) + ")('" + body + "')"

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*Buffer\s*\.\s*from"
        r"\s*\(\s*(" + _str_lit + r")\s*(?:,\s*("
        + _str_lit + r"))?\s*\)\s*\.\s*toString\s*"
        r"\([^()]*\)\s*\)",
        _buffer_arg, entry_src)
    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*new\s+URL\s*\(\s*("
        + _str_lit + r")(?:\s*,\s*" + _str_lit
        + r")?\s*\)\s*\.\s*(?:pathname|href)\s*\)",
        lambda m: "(" + m.group(1) + ")(" + m.group(2) + ")",
        entry_src)

    def _decoder_arg(m):
        try:
            value = bytes(int(n) for n in
                          re.findall(r"\d+", m.group(2))
                          ).decode()
        except Exception:
            return m.group(0)
        return "(" + m.group(1) + ")('" + value + "')"

    entry_src = re.sub(
        r"(" + _callee_expr + r")\s*\(\s*new\s+TextDecoder"
        r"\s*\(\s*\)\s*\.\s*decode\s*\(\s*new\s+Uint8Array"
        r"\s*\(\s*\[([\d\s,]+)\]\s*\)\s*\)\s*\)",
        _decoder_arg, entry_src)
    entry_src = re.sub(
        _path_list + r"\s*\.\s*(?:forEach|map|filter"
        r"|flatMap)\s*\(\s*(?:\(\s*([\w$]+)\s*\)"
        r"|([\w$]+))\s*=>\s*\{?\s*(?:return\s+)?("
        + _callee_expr + r")\s*\(\s*(?:(?:\2|\3)\s*\.\s*"
        r"(?:trim|toString|toLowerCase|toUpperCase"
        r"|normalize)\s*\(\s*\)|(?:\2|\3)\s*\.\s*"
        r"(?:slice|substring)\s*\(\s*0\s*\)"
        r"|String\s*\(\s*(?:\2|\3)\s*\)"
        r"|(?:\2|\3)\s*\+\s*['\"]['\"]"
        r"|['\"]['\"]\s*\+\s*(?:\2|\3))\s*\)",
        lambda m: _callback_calls(m.group(4), m.group(1)),
        entry_src)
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
        r"(?:default|\*(?:(?:\s|/\*[^*]*\*/)+as(?:\s|/\*[^*]*\*/)+\w+)?"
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
        r"(?:default|\*(?:(?:\s|/\*[^*]*\*/)+as(?:\s|/\*[^*]*\*/)+\w+)?"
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
        if not line.strip().startswith("import"))
    # cluster52: a spaced optional-chain call (require ?. (...),
    # require.include ?. (...)) bundles like the tight ?.(
    # form; only the tight spelling was normalised and the
    # spaced form read 0.
    joined = re.sub(r"\?\." + _CALL_GAP + r"\(", "(", joined)
    # require with a line/multiple-block comment gap
    # (require //x\n("./heavy")) pulls like require("./heavy")
    # but read 0 (fix24).
    # cluster49: window['require'](...) and the parenthesised
    # callee (require)('...') bundle exactly like require(...)
    # and measured 0.
    # cluster53: a comment gap or parentheses around the
    # specifier (require(/*c*/'./x'), require(('./x'))) bundle
    # exactly like require('./x'); both read 0.
    # cluster55: __webpack_require__('./x') / (123) is the
    # synchronous bundled-module pull itself and read 0;
    # __webpack_require__.e (async chunk ensure) stays
    # uncounted, like require.ensure.
    count += len(re.findall(
        r"(?:\brequire|__webpack_require__"
        r"|\[['\"](?:require|__webpack_require__)['\"]\])" + _CALL_GAP
        + r"\)?" + _CALL_GAP + r"\(" + _CALL_GAP
        + r"(?:\(" + _CALL_GAP + r")*(?:['\"`]|\d)", joined))
    # cluster63: __webpack_require__(...['./x']) spreads the
    # same argument list and read 0 (require(...['./x']) is
    # already counted by the AMD dependency-array loop).
    count += len(re.findall(
        r"\b__webpack_require__" + _CALL_GAP + r"\(" + _CALL_GAP
        + r"\.\.\." + _CALL_GAP + r"\[" + _CALL_GAP
        + r"(?:['\"`]|\d)", joined))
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
    # cluster50: whitespace/comment gaps around the member dots
    # (import . meta . glob, require . context, System .
    # register, spaced ?. and bracket access) are ordinary JS
    # spelling and pull exactly like the tight forms; all read 0.
    # cluster55: any truthy eager value pulls eagerly, not
    # only true/1 -- eager: 2 / 10 / 0.5 / -1 / 'x' / [] / {}
    # / Boolean(1) / !!'x' / !'' / ~0 / Symbol() all read 0
    # (even eager: 10, where the old 1 alternative failed its
    # word boundary). Falsy 0 / 0n / '' / null / undefined /
    # NaN / false stay uncounted.
    _eager_value = (
        r"true(?![\w$])|!0|!!1|!false(?![\w$])|!!true(?![\w$])|Infinity(?![\w$])"
        r"|-?(?:[1-9]\d*(?:\.\d*)?|0\.\d*[1-9]\d*"
        r"|\.\d*[1-9]\d*|0[xX][0-9a-fA-F]*[1-9a-fA-F]"
        r"[0-9a-fA-F]*)n?"
        r"|'[^'\n]+'|\"[^\"\n]+\"|`[^`]+`"
        r"|\[|\{|Boolean\s*\(|Symbol\s*\("
        r"|!!\s*(?:'[^']+'|\"[^\"]+\"|`[^`]+`|\[|\{)"
        r"|!\s*(?:''|\"\"|``|null|undefined|false|NaN"
        r"|0(?![\d.]))"
        r"|~\s*(?:0|[1-9]\d*)"
        r"|function\b|class\b|new\s|/[^/\n]")
    for m in re.finditer(
            r"import" + _CALL_GAP + r"\." + _CALL_GAP + r"meta"
            + _CALL_GAP + r"(?:(?:\?\.|\.)" + _CALL_GAP
            + r"glob(EagerDefault|Eager)?"
            r"|(?:\?\." + _CALL_GAP + r")?\[['\"]glob(EagerDefault|Eager)?['\"]\])"
            + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        if m.group(1) or m.group(2) or re.search(
                r"(?:(?<![\w$'\"])['\"]?eager['\"]?"
                r"|\[\s*['\"`]eager['\"`]\s*\])"
                + _CALL_GAP + r":" + _CALL_GAP
                + r"(?:" + _eager_value + r")",
                entry_src[m.end():i]):
            count += 1
    for m in re.finditer(
            r"\brequire" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"context"
            r"|(?:\?\." + _CALL_GAP + r")?\[['\"]context['\"]\])"
            + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        # 'weak' loads nothing new (like resolveWeak, cluster44);
        # only sync/eager context modes pull into the entry.
        if not re.search(
                r"['\"`](?:lazy|lazy-once|weak)['\"`]"
                r"|mode\s*:\s*['\"`](?:lazy|lazy-once|weak)['\"`]",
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
        # cluster52: a backtick eager value and a comment gap
        # before the colon are the same magic comment; both
        # read 0 (backtick form was a recorded exclusion).
        if re.search(r"webpackMode" + _CALL_GAP + r":" + _CALL_GAP
                     + r"['\"`]eager['\"`]",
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
        + r"|(?:\?\." + _CALL_GAP + r")?\[['\"](?:include|resolve)['\"]\])"
        + _CALL_GAP + r"\)?" + _CALL_GAP
        + r"(?:\?\." + _CALL_GAP + r")?\(" + _CALL_GAP
        + r"(?:\.\.\." + _CALL_GAP + r"\[" + _CALL_GAP + r")?"
        + r"(?:\(" + _CALL_GAP + r")*['\"`]",
        joined))
    # cluster55: createRequire(import.meta.url)('./heavy') --
    # Node's ESM require factory called in the same expression
    # (also ?.() and .resolve('./heavy')) -- pulls exactly
    # like require(...) and read 0. A bare createRequire(...)
    # assignment pulls nothing yet; the alias call stays
    # uncounted, like const r = require.
    # cluster56: the factory callee itself in bracket-global
    # (module['createRequire'](url)('./x')), optional-chain
    # (createRequire?.(url)('./x')) and parenthesised
    # ((createRequire)(url)('./x')) spelling, a bracket
    # ['resolve'] tail, and indirect invocation of the
    # factory result (.call/.apply(thisArg, './x'),
    # .bind(thisArg, './x')()) pull exactly like the plain
    # chained form; all read 0. A bare bind stays uncounted.
    for m in re.finditer(
            r"(?:\(" + _CALL_GAP + r")*"
            r"(?:\bcreateRequire|\[['\"]createRequire['\"]\])"
            + _CALL_GAP + r"\)*" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        if re.match(
                _CALL_GAP + r"\)*" + _CALL_GAP
                + r"(?:(?:(?:\?\.|\.)" + _CALL_GAP + r"resolve\b"
                + r"|(?:\?\." + _CALL_GAP
                + r")?\[['\"]resolve['\"]\])"
                + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\("
                + r"|(?:\?\." + _CALL_GAP + r")?\()"
                + _CALL_GAP + r"(?:\.\.\." + _CALL_GAP + r"\["
                + _CALL_GAP + r")?"
                + r"(?:\(" + _CALL_GAP + r")*['\"`]"
                + r"|(?:\?\.|\.)" + _CALL_GAP + r"(?:call|apply)\b"
                + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\("
                + _CALL_GAP + r"(?:null|undefined|this|[\w$]+)"
                + _CALL_GAP + r"," + _CALL_GAP + r"\[?" + _CALL_GAP
                + r"['\"`]"
                + r"|(?:\?\.|\.)" + _CALL_GAP + r"bind\b"
                + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\("
                + _CALL_GAP + r"(?:null|undefined|this|[\w$]+)"
                + _CALL_GAP + r"," + _CALL_GAP
                + r"['\"`][^'\"`]*['\"`]" + _CALL_GAP + r"\)"
                + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\(",
                entry_src[i:]):
            count += 1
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
            r"|System" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"register"
            r"|(?:\?\." + _CALL_GAP + r")?\[['\"]register['\"]\])"
            r"|\[['\"](?:define|requirejs|require)['\"]\])"
            + _CALL_GAP + r"\)?" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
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
            + _CALL_GAP + r"\)?" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
        depth, i = 1, m.end()
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        count += len(re.findall(
            r"['\"`][^'\"`]*['\"`]", entry_src[m.end():i - 1]))
    # cluster51: indirect invocation pulls exactly like the direct
    # call but measured 0 -- require.call/apply/bind()(),
    # define/requirejs/System.register/require.context/
    # import.meta.glob/importScripts .call/.apply, and
    # Reflect.apply(callee, thisArg, [args]). The thisArg is
    # skipped; dependency arrays count their strings, context
    # lazy modes and non-eager glob stay uncounted, and a bare
    # bind without invocation pulls nothing yet.
    _callee = (
        r"(?:(?P<amd>define|requirejs)"
        r"|System" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"(?P<reg>register)"
        r"|(?:\?\." + _CALL_GAP + r")?\[[\"']register[\"']\])"
        r"|require" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP
        + r"(?P<ctx>context|include|resolve)\b"
        r"|(?:\?\." + _CALL_GAP
        + r")?\[[\"'](?P<ctxb>context|include|resolve)[\"']\])"
        r"|import" + _CALL_GAP + r"\." + _CALL_GAP + r"meta"
        + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP
        + r"(?P<glob>glob(?:EagerDefault|Eager)?)"
        r"|(?:\?\." + _CALL_GAP
        + r")?\[[\"'](?P<globb>glob(?:EagerDefault|Eager)?)[\"']\])"
        r"|(?P<plain>require|importScripts|__webpack_require__)"
        r"|\[[\"'](?P<plainb>require|importScripts|define|requirejs)[\"']\])")

    def _args_from(pos):
        depth, i = 1, pos
        while i < len(entry_src) and depth:
            depth += {"(": 1, ")": -1}.get(entry_src[i], 0)
            i += 1
        return entry_src[pos:i - 1], i

    def _indirect(kind, args):
        if kind in ("define", "requirejs", "register"):
            bracket = args.find("[")
            if bracket < 0:
                return 0
            depth, j = 1, bracket + 1
            while j < len(args) and depth:
                depth += {"[": 1, "]": -1}.get(args[j], 0)
                j += 1
            return len(re.findall(
                r"['\"`][^'\"`]*['\"`]", args[bracket:j]))
        if kind == "context":
            return 0 if re.search(
                r"['\"`](?:lazy|lazy-once|weak)['\"`]", args) else 1
        if kind.startswith("glob"):
            if kind != "glob" or re.search(
                    r"(?:(?<![\w$'\"])['\"]?eager['\"]?"
                    r"|\[\s*['\"`]eager['\"`]\s*\])"
                    + _CALL_GAP + r":" + _CALL_GAP
                    + r"(?:" + _eager_value + r")", args):
                return 1
            return 0
        strings = re.findall(r"['\"`][^'\"`]*['\"`]", args)
        return len(strings) if kind == "importScripts" else min(
            len(strings), 1)

    def _kind_of(m):
        return (m.group("amd") or m.group("reg") or m.group("ctx")
                or m.group("ctxb") or m.group("glob")
                or m.group("globb") or m.group("plain")
                or m.group("plainb"))

    for m in re.finditer(
            _callee + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP
            + r"(?P<verb>call|apply|bind)\b"
            r"|(?:\?\." + _CALL_GAP
            + r")?\[[\"'](?P<verbb>call|apply|bind)[\"']\])"
            # cluster52: require.call?.(...) and the
            # parenthesised (require.call)(...) invoke exactly
            # like require.call(...); both read 0.
            + _CALL_GAP + r"\)?" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\(", entry_src):
        verb = m.group("verb") or m.group("verbb")
        args, end = _args_from(m.end())
        # cluster63: define.call(...[null, ['./a'], cb]) /
        # import.meta.glob.call(...[null, './x', {eager:true}])
        # spread the same argument list; the wrapper bracket
        # hid every top-level comma, so rest read empty and
        # the pull read 0 (context.call read 1 only because
        # an empty rest has no lazy mode -- its lazy spread
        # form would false-count). Unwrap one spread array.
        _spread = re.match(r"\s*\.\.\.\s*\[", args)
        if _spread and args.rstrip().endswith("]"):
            args = args[_spread.end():args.rstrip().rfind("]")]
        depth, cut = 0, None
        for idx, ch in enumerate(args):
            depth += {"(": 1, "[": 1, "{": 1,
                      ")": -1, "]": -1, "}": -1}.get(ch, 0)
            if ch == "," and depth == 0:
                cut = idx + 1
                break
        rest = args[cut:] if cut is not None else ""
        # cluster52: bind(...)?.() and bind(...).call/apply(...)
        # invoke the bound pull like bind(...)(); only the
        # immediate () spelling counted, the rest read 0.
        if verb == "bind" and not re.match(
                _CALL_GAP + r"(?:(?:\?\.)?" + _CALL_GAP + r"\("
                r"|(?:\?\.|\.)" + _CALL_GAP + r"(?:call|apply)\b"
                + _CALL_GAP + r"(?:\?\.)?" + _CALL_GAP + r"\()",
                entry_src[end:]):
            continue
        count += _indirect(_kind_of(m), rest)
    # cluster52: Reflect['apply'] / Reflect?.apply /
    # Reflect.apply?.(...) / globalThis['Reflect'].apply and a
    # qualified callee (Reflect.apply(window.define, ...),
    # Reflect.apply(window['require'], ...)) pull exactly like
    # Reflect.apply(define, ...); all read 0.
    # cluster53: Reflect.construct(callee, [args]) invokes the
    # callee exactly like Reflect.apply, and a parenthesised
    # callee (Reflect.apply((require), ...)) is the same pull;
    # both read 0.
    # cluster55: a parenthesised Reflect callee
    # ((Reflect.apply)(require, ...)) invokes exactly like
    # Reflect.apply(...) and read 0.
    for m in re.finditer(
            r"(?:\(" + _CALL_GAP + r")*"
            r"(?:\bReflect|\[['\"]Reflect['\"]\])" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"(?:apply|construct)\b"
            r"|(?:\?\." + _CALL_GAP
            + r")?\[[\"'](?:apply|construct)[\"']\])"
            + _CALL_GAP + r"\)*" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\("
            + _CALL_GAP, entry_src):
        # cluster62: Reflect.apply(...[require, null, ['./x']])
        # spreads the same argument list, and
        # Reflect.apply(createRequire(url), null, ['./x'])
        # invokes the factory's require exactly like
        # Reflect.apply(require, ...); both read 0 (the
        # createRequire .call/.apply forms already counted).
        spread = re.match(r"\.\.\." + _CALL_GAP + r"\[",
                          entry_src[m.end():])
        base = m.end() + (spread.end() if spread else 0)
        factory = re.match(
            r"(?:\(" + _CALL_GAP + r")*(?:(?:\w+" + _CALL_GAP
            + r"(?:\?\.|\.)" + _CALL_GAP
            + r")?createRequire|\w+" + _CALL_GAP
            + r"\[['\"]createRequire['\"]\])" + _CALL_GAP
            + r"\(", entry_src[base:])
        if factory:
            _fargs, fend = _args_from(base + factory.end())
            args, _end = _args_from(m.end())
            count += _indirect(
                "require",
                entry_src[fend:m.end() + len(args)])
            continue
        inner = re.match(
            r"(?:\(" + _CALL_GAP + r")*(?:\w+" + _CALL_GAP
            + r"(?:\?\.|\.)" + _CALL_GAP
            + r"|\w+(?=\[))?" + _callee, entry_src[base:])
        if not inner:
            continue
        args, _end = _args_from(m.end())
        count += _indirect(
            _kind_of(inner),
            args[(base - m.end()) + inner.end():])
    # cluster52: double-indirect invocation --
    # Function.prototype.call.call(require, null, './heavy'),
    # require.call.call(require, null, './heavy'),
    # Function.prototype.call.apply(require, [null, './heavy'])
    # -- pulls exactly like require.call(...); all read 0.
    # The first argument is the callee; an outer apply wraps
    # [thisArg, ...args], an outer call passes thisArg first.
    # cluster53: bracket verb access (require['call']['call'],
    # Function.prototype['call'].call, Function['prototype']
    # .call.call) and a parenthesised first-argument callee
    # are the same double-indirect pull; all read 0.
    # cluster55: a parenthesised double-indirect callee
    # ((Function.prototype.call).call(require, ...),
    # (require.call).call(...)) pulls exactly like the bare
    # form and read 0.
    for m in re.finditer(
            r"(?:\(" + _CALL_GAP + r")*(?:Function" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"prototype"
            r"|(?:\?\." + _CALL_GAP + r")?\[[\"']prototype[\"']\])|"
            + _callee + r")" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"(?:call|apply)\b"
            r"|(?:\?\." + _CALL_GAP
            + r")?\[[\"'](?:call|apply)[\"']\])"
            + _CALL_GAP + r"\)*" + _CALL_GAP
            + r"(?:(?:\?\.|\.)" + _CALL_GAP
            + r"(?P<outer>call|apply)\b"
            r"|(?:\?\." + _CALL_GAP
            + r")?\[[\"'](?P<outerb>call|apply)[\"']\])"
            + _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\("
            + _CALL_GAP, entry_src):
        # cluster62: the first argument may be the factory's
        # require -- Function.prototype.call.call(
        # createRequire(url), null, './x') -- and read 0.
        factory = re.match(
            r"(?:\(" + _CALL_GAP + r")*(?:(?:\w+" + _CALL_GAP
            + r"(?:\?\.|\.)" + _CALL_GAP
            + r")?createRequire|\w+" + _CALL_GAP
            + r"\[['\"]createRequire['\"]\])" + _CALL_GAP
            + r"\(", entry_src[m.end():])
        if factory:
            _fargs, fend = _args_from(m.end() + factory.end())
            args, _end = _args_from(m.end())
            rest = entry_src[fend:m.end() + len(args)]
            rest = rest.lstrip().lstrip(")").lstrip()
            if rest.startswith(","):
                rest = rest[1:].lstrip()
            if (m.group("outer") or m.group("outerb")) == "call":
                depth, cut = 0, None
                for idx, ch in enumerate(rest):
                    depth += {"(": 1, "[": 1, "{": 1,
                              ")": -1, "]": -1,
                              "}": -1}.get(ch, 0)
                    if ch == "," and depth == 0:
                        cut = idx + 1
                        break
                rest = rest[cut:] if cut is not None else ""
            count += _indirect("require", rest)
            continue
        inner = re.match(
            r"(?:\(" + _CALL_GAP + r")*(?:\w+" + _CALL_GAP
            + r"(?:\?\.|\.)" + _CALL_GAP
            + r"|\w+(?=\[))?" + _callee, entry_src[m.end():])
        if not inner:
            continue
        args, _end = _args_from(m.end())
        # A parenthesised callee leaves its closing paren(s)
        # before the comma; strip them or the thisArg cut
        # below never sees a top-level comma.
        rest = args[inner.end():].lstrip().lstrip(")").lstrip()
        if rest.startswith(","):
            rest = rest[1:].lstrip()
        if (m.group("outer") or m.group("outerb")) == "call":
            depth, cut = 0, None
            for idx, ch in enumerate(rest):
                depth += {"(": 1, "[": 1, "{": 1,
                          ")": -1, "]": -1, "}": -1}.get(ch, 0)
                if ch == "," and depth == 0:
                    cut = idx + 1
                    break
            rest = rest[cut:] if cut is not None else ""
        count += _indirect(_kind_of(inner), rest)
    # cluster57: a wrapped callee expression pulls exactly
    # like the bare callee but read 0 in every spelling where
    # the callee is not immediately before the call paren:
    # double-parenthesised ((require))('./x') / ((define))([...])
    # / ((System.register))([...]), parenthesised or sequence
    # member callees (require.context)(...) / (0, import.meta
    # .glob)(..., {eager: true}) (the plain forms were already
    # counted through the ) before (), the member forms were
    # not), the then-branch of a conditional callee
    # (cond ? require : fallback)('./x') (the else-branch form
    # already counted), and a logical first operand
    # (require || fallback)('./x') / (define ?? fallback)([...])
    # / (importScripts && fallback)('./x') (the second-operand
    # form already counted). Optional-call tails (cond ?
    # require : fallback)?.('./x') pull the same way. Lazy
    # context modes, non-eager glob and a factory-only define
    # stay uncounted through _indirect; a wrapped call whose
    # other branch/operand is itself a counted pull callee is
    # one call site and is not double-counted.
    _wrapped = (
        r"(?:(?P<factory>createRequire)"
        r"|(?:\w+" + _CALL_GAP + r"(?:\?\.|\.)" + _CALL_GAP
        + r"|\w+(?=\[))?" + _callee + r")")
    _tail = _CALL_GAP + r"(?:\?\." + _CALL_GAP + r")?\("
    # cluster60: a branch/operand callee parenthesised in
    # place ((require) || g)('./x'), (a ? (require) : g)('./x'),
    # (g || (require.context))('./x') and an assignment-
    # expression callee (a ? x = require : g)('./x'),
    # (x = require || g)('./x'), (x = require.context)('./x')
    # pull exactly like the bare branch/operand forms, but
    # every wrapped pattern expected the callee immediately
    # after '?' / ':' / the logical operator and all read 0
    # (plain assignment callees already counted through the
    # ')' before '('; member/glob assignment callees did
    # not). _branch_open is the optional '(' run or
    # assignment prefix before the callee; the matching
    # closers are allowed after it in each pattern below.
    _assign = (r"[\w$]+(?:\s*\.\s*[\w$]+)?" + _CALL_GAP
               + r"(?:\|\|=|&&=|\?\?=|=(?![=>]))" + _CALL_GAP)
    # cluster58: the conditional patterns forbade parentheses
    # in the condition, so the everyday spelling
    # (check() ? require : fallback)('./x') read 0 in the
    # then-branch, and its else-branch member mirror
    # (check() ? fallback : require.context)(...) read 0 too
    # (the plain else-branch already counted). The condition
    # may contain nested parenthesised calls (bounded depth)
    # and quoted strings; a top-level semicolon still ends
    # it, so a match cannot cross statements.
    _quoted = r"(?:'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`)"
    # cluster59: an optional chain in the condition
    # (cond?.x ? require : fallback)('./x') read 0 in the
    # then-branch and its else-member mirror, because the
    # condition atom forbade every '?'. '?.' is one atom;
    # the ternary '?' is still the one not followed by '.'.
    _cond_atom = r"(?:" + _quoted + r"|\?\.|[^();?'\"`])"
    _paren_atom = r"(?:" + _quoted + r"|[^()'\"`])"
    _paren = r"\((?:" + _paren_atom + r")*\)"
    for _depth in range(2):
        _paren = (r"\((?:" + _paren_atom + r"|" + _paren
                  + r")*\)")
    _cond = r"(?:" + _cond_atom + r"|" + _paren + r")*?"
    # cluster61: a sequence-expression callee in a branch /
    # operand -- (a ? (0, require) : g)('./x'),
    # (a ? g : (0, require.context))(...) -- pulls exactly
    # like the bare branch callee, but _branch_open knew only
    # parens and assignment prefixes and both read 0. The
    # sequence segment is everything up to the last top-level
    # comma before the callee; a pull name discarded earlier
    # in the sequence ((require, g)('./x')) is not the callee
    # and stays uncounted.
    _seq = r"(?:[^;()]|" + _paren + r")*?,"
    _branch_open = (r"(?:\(+(?:" + _assign + r")?(?:"
                    + _seq + _CALL_GAP + r"\(?)?|"
                    + _assign + r"\(?)?")

    def _wrapped_kind(m):
        # System['register'] is the one _callee alternative
        # without a named group; it is the register kind.
        return m.group("factory") or _kind_of(m) or "register"

    def _wrapped_count(m):
        kind = _wrapped_kind(m)
        args, end = _args_from(m.end())
        if kind == "createRequire":
            if re.match(
                    _CALL_GAP + r"\)*" + _CALL_GAP
                    + r"(?:(?:(?:\?\.|\.)" + _CALL_GAP
                    + r"resolve\b"
                    + r"|(?:\?\." + _CALL_GAP
                    + r")?\[['\"]resolve['\"]\])"
                    + _CALL_GAP + r"(?:\?\." + _CALL_GAP
                    + r")?\("
                    + r"|(?:\?\." + _CALL_GAP + r")?\()"
                    + _CALL_GAP + r"(?:\(" + _CALL_GAP
                    + r")*['\"`]"
                    + r"|(?:\?\.|\.)" + _CALL_GAP
                    + r"(?:call|apply)\b"
                    + _CALL_GAP + r"(?:\?\." + _CALL_GAP
                    + r")?\("
                    + _CALL_GAP + r"(?:null|undefined|this|[\w$]+)"
                    + _CALL_GAP + r"," + _CALL_GAP + r"\[?"
                    + _CALL_GAP + r"['\"`]"
                    + r"|(?:\?\.|\.)" + _CALL_GAP + r"bind\b"
                    + _CALL_GAP + r"(?:\?\." + _CALL_GAP
                    + r")?\("
                    + _CALL_GAP + r"(?:null|undefined|this|[\w$]+)"
                    + _CALL_GAP + r"," + _CALL_GAP
                    + r"['\"`][^'\"`]*['\"`]" + _CALL_GAP
                    + r"\)" + _CALL_GAP
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[end:]):
                return 1
            return 0
        return _indirect(kind, args)

    def _inner_branch_paren(pos):
        before = entry_src[:pos].rstrip()
        return before.endswith(("||", "&&", "??", "?", ":"))

    def _other_branch_counted(rest, kind):
        # The else-branch / second operand already counted
        # through its own spelling (it sits right before the
        # call paren), except context/glob member callees,
        # whose patterns need the paren right after the name.
        # An other branch ending in ')' is parenthesised or
        # extra-paren wrapped: its own spelling is counted by
        # the mirror pattern only when this branch is not a
        # pull callee, so here it is not counted yet.
        if rest.strip().endswith(")"):
            return False
        m = re.search(_wrapped + _CALL_GAP + r"$", rest.strip())
        if not m:
            return False
        other = _wrapped_kind(m)
        return not (other == "context"
                    or other.startswith("glob"))

    # cluster59: three or more wrapping parens
    # (((require)))('./x') read 0 -- the loop above knew
    # exactly two. Any depth >= 2 is the same callee.
    for m in re.finditer(
            r"\(\(+" + _CALL_GAP + _wrapped + _CALL_GAP
            + r"\)\)+" + _tail, entry_src):
        if m.group("factory"):
            continue  # ((createRequire))(...) already counted
        count += _wrapped_count(m)
    # cluster61: the sequence prefix knew only a literal 0
    # ((0, require.context)(...)); any discarded sequence
    # element ((check(), require.context)(...),
    # (g, h, import.meta.glob)(..., {eager: true})) and a
    # parenthesised callee after the comma
    # ((g, (require.context))(...) read 0, as did a plain
    # callee under extra parens (((g, require))('./x')).
    # Context/glob count either way; a plain callee counts
    # only under extra closers (the single-paren form
    # already counted through its own spelling).
    for m in re.finditer(
            r"\(" + _CALL_GAP + r"(?P<seq>" + _seq + _CALL_GAP
            + r"\(?)?" + _wrapped + _CALL_GAP
            + r"(?P<close>\)+)" + _tail, entry_src):
        if _inner_branch_paren(m.start()):
            continue
        kind = _wrapped_kind(m)
        if m.group("seq"):
            if kind == "context" or kind.startswith("glob") \
                    or len(m.group("close")) > 1:
                count += _wrapped_count(m)
        elif (kind == "context" or kind.startswith("glob")) \
                and len(m.group("close")) == 1:
            count += _wrapped_count(m)
    for m in re.finditer(
            r"\(" + _cond + r"\?(?!\.)" + _CALL_GAP
            + _branch_open + _wrapped
            + _CALL_GAP + r"\)*" + _CALL_GAP
            + r":(?P<rest>[^;]*?)\)" + _tail,
            entry_src):
        kind = _wrapped_kind(m)
        if _other_branch_counted(m.group("rest"), kind):
            continue
        count += _wrapped_count(m)
    for m in re.finditer(
            r"\(" + _CALL_GAP + _branch_open + _wrapped
            + _CALL_GAP + r"(?P<closers>\)*)" + _CALL_GAP
            + r"(?:\|\||\?\?|&&)(?P<rest>[^;]*?)\)" + _tail,
            entry_src):
        # (g || (require) || h)('./x'): the inner '(require)'
        # also matches as a phantom first operand; the middle
        # pattern counts that call site. A nested logical
        # branch (a ? (require || g) : h) has no closers
        # after the callee and is a real call site.
        if m.group("closers") and _inner_branch_paren(m.start()):
            continue
        kind = _wrapped_kind(m)
        if _other_branch_counted(m.group("rest"), kind):
            continue
        count += _wrapped_count(m)
    # The mirror image: a context/glob member callee in the
    # else-branch or as the logical second operand
    # ((cond ? fallback : require.context)(...),
    # (fallback || import.meta.glob)(..., {eager: true}))
    # also read 0, because the member patterns need the call
    # paren right after the name; the plain callees in that
    # position already counted. Skip when the other branch /
    # first operand is itself a pull callee: that call site
    # was already counted once above.
    # cluster59: the else-branch / second operand wrapped in
    # extra parens ((cond ? g : require))('./x') /
    # ((g || require))('./x') read 0 for every kind, plain
    # included: the then-branch / first-operand patterns
    # above swallow the extra ')' into their rest group, but
    # here the callee sits right before the closers. Allow
    # extra closers; a plain callee counts only with them
    # (the single-paren form already counted), a context/
    # glob callee counts either way as before.
    for pattern in (
            r"\(" + _cond + r"\?(?!\.)(?P<prefix>[^;]*?):"
            + _CALL_GAP + _branch_open + _wrapped + _CALL_GAP
            + r"(?P<close>\)+)" + _tail,
            r"\((?P<prefix>[^;]*?)(?:\|\||\?\?|&&)"
            + _CALL_GAP + _branch_open + _wrapped + _CALL_GAP
            + r"(?P<close>\)+)" + _tail):
        for m in re.finditer(pattern, entry_src):
            kind = _wrapped_kind(m)
            if not (kind == "context"
                    or kind.startswith("glob")
                    or len(m.group("close")) > 1):
                continue
            if re.fullmatch(
                    _wrapped,
                    m.group("prefix").strip().strip("()").strip()):
                continue
            count += _wrapped_count(m)
    # cluster59: a pull callee as a middle logical operand
    # (g || require || fallback)('./x') read 0 -- the first
    # operand and the last operand spellings counted, the
    # middle one did not, for every kind and operator. Skip
    # when an outer operand is itself a pull callee: that
    # call site already counted once.
    for m in re.finditer(
            r"\(\(*(?P<prefix>[^;]*?)(?:\|\||\?\?|&&)"
            + _CALL_GAP + _branch_open + _wrapped + _CALL_GAP
            + r"\)*" + _CALL_GAP
            + r"(?:\|\||\?\?|&&)(?P<rest>[^;]*?)\)\)*"
            + _tail, entry_src):
        if re.search(_wrapped, m.group("prefix")):
            continue
        if re.search(_wrapped + _CALL_GAP + r"$",
                      m.group("rest").strip().rstrip(")").strip()):
            continue
        count += _wrapped_count(m)
    for m in re.finditer(
            r"\(" + _CALL_GAP + _assign + r"\(?"
            + _wrapped + _CALL_GAP + r"\)+" + _tail,
            entry_src):
        if _inner_branch_paren(m.start()):
            continue
        kind = _wrapped_kind(m)
        if kind == "context" or kind.startswith("glob"):
            count += _wrapped_count(m)
    # cluster61: a nested-ternary callee -- (a ? b ? require
    # : g : h)('./x'), (a ? g : b ? require : h)('./x') --
    # pulls exactly like the single-ternary branch callee,
    # but every conditional pattern knew one '?' and the
    # nested forms read 0 (the innermost else plain callee
    # already counted through its own spelling). The inner
    # condition may itself be a ternary condition, so a
    # triple nest counts too. A call site whose other
    # branch already counted is not double-counted.
    _cond2 = (r"(?:" + _quoted + r"|\?\.|" + _paren
              + r"|[^();?:'\"`]|\?(?!\.))*?")
    for m in re.finditer(
            r"\(" + _cond + r"\?(?!\.)" + _CALL_GAP + _cond2
            + r"\?(?!\.)" + _CALL_GAP + _branch_open + _wrapped
            + _CALL_GAP + r"\)*" + _CALL_GAP
            + r":(?P<inner>[^;]*?):(?P<rest>[^;]*?)\)" + _tail,
            entry_src):
        if _other_branch_counted(m.group("rest"), ""):
            continue
        count += _wrapped_count(m)
    for m in re.finditer(
            r"\(" + _cond + r"\?(?!\.)(?P<prefix>[^;]*?):"
            + _CALL_GAP + _cond2 + r"\?(?!\.)" + _CALL_GAP
            + _branch_open + _wrapped + _CALL_GAP + r"\)*"
            + _CALL_GAP + r":(?P<rest>[^;]*?)\)" + _tail,
            entry_src):
        prefix = m.group("prefix").strip().strip("()").strip()
        if re.fullmatch(_wrapped, prefix):
            continue
        if "?" in m.group("prefix") and re.search(
                _wrapped, m.group("prefix")):
            continue
        if _other_branch_counted(m.group("rest"), ""):
            continue
        count += _wrapped_count(m)
    for m in re.finditer(
            r"\(" + _cond + r"\?(?!\.)" + _CALL_GAP + _cond2
            + r"\?(?!\.)(?P<prefix>[^;]*?):" + _CALL_GAP
            + _branch_open + _wrapped + _CALL_GAP + r"\)*"
            + _CALL_GAP + r":(?P<rest>[^;]*?)\)" + _tail,
            entry_src):
        prefix = m.group("prefix").strip().strip("()").strip()
        if re.fullmatch(_wrapped, prefix):
            continue
        if "?" in m.group("prefix") and re.search(
                _wrapped, m.group("prefix")):
            continue
        if _other_branch_counted(m.group("rest"), ""):
            continue
        count += _wrapped_count(m)
    # cluster61: a wrapped indirect callee -- the then-branch
    # (a ? require.call : g)(null, './x'), the first/middle
    # logical operand ((require.call || g)(...),
    # (g || require.call || h)(...)), a parenthesised or
    # assignment branch callee, and the Reflect forms in the
    # same positions ((a ? Reflect.apply : g)(require, null,
    # ['./x'])) -- invokes exactly like the direct indirect
    # call, but the indirect loops knew only a callee right
    # before the call paren (the else-branch / second
    # operand spellings) and all of these read 0. The
    # double-indirect wrapped callee ((a ?
    # Function.prototype.call.call : g)(require, null,
    # './x')) read 0 in every wrapped position, mirror
    # included. Lazy context, non-eager glob, a factory-only
    # define and a bare bind stay uncounted through
    # _indirect; a wrapped call whose other branch/operand
    # already counted is not double-counted.
    _iverb = (r"(?:(?:\?\.|\.)" + _CALL_GAP
              + r"(?P<iverb>call|apply|bind)\b"
              r"|(?:\?\." + _CALL_GAP
              + r")?\[[\"'](?P<iverbb>call|apply|bind)[\"']\])")
    _indirect_wrapped = _wrapped + _CALL_GAP + _iverb
    _reflect_wrapped = (
        r"(?:\w+" + _CALL_GAP + r"(?:\?\.|\.)" + _CALL_GAP
        + r")?(?:\bReflect|\[['\"]Reflect['\"]\])" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP
        + r"(?:apply|construct)\b"
        r"|(?:\?\." + _CALL_GAP
        + r")?\[[\"'](?:apply|construct)[\"']\])")
    _double_wrapped = (
        r"(?:Function" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"prototype"
        r"|(?:\?\." + _CALL_GAP + r")?\[[\"']prototype[\"']\])|"
        + r"(?:\w+" + _CALL_GAP + r"(?:\?\.|\.)" + _CALL_GAP
        + r"|\w+(?=\[))?" + _callee + r")" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP + r"(?:call|apply)\b"
        r"|(?:\?\." + _CALL_GAP
        + r")?\[[\"'](?:call|apply)[\"']\])" + _CALL_GAP
        + r"(?:(?:\?\.|\.)" + _CALL_GAP
        + r"(?P<douter>call|apply)\b"
        r"|(?:\?\." + _CALL_GAP
        + r")?\[[\"'](?P<douterb>call|apply)[\"']\])")

    def _skip_this_arg(args):
        depth, cut = 0, None
        for idx, ch in enumerate(args):
            depth += {"(": 1, "[": 1, "{": 1,
                      ")": -1, "]": -1, "}": -1}.get(ch, 0)
            if ch == "," and depth == 0:
                cut = idx + 1
                break
        return args[cut:] if cut is not None else ""

    def _indirect_wrapped_count(m):
        if m.group("factory"):
            return 0
        verb = m.group("iverb") or m.group("iverbb")
        args, end = _args_from(m.end())
        if verb == "bind" and not re.match(
                _CALL_GAP + r"(?:(?:\?\.)?" + _CALL_GAP + r"\("
                r"|(?:\?\.|\.)" + _CALL_GAP + r"(?:call|apply)\b"
                + _CALL_GAP + r"(?:\?\.)?" + _CALL_GAP + r"\()",
                entry_src[end:]):
            return 0
        return _indirect(_wrapped_kind(m), _skip_this_arg(args))

    def _reflect_wrapped_count(m):
        args, _end = _args_from(m.end())
        inner = re.match(
            _CALL_GAP + r"(?:\(" + _CALL_GAP + r")*(?:\w+"
            + _CALL_GAP + r"(?:\?\.|\.)" + _CALL_GAP
            + r"|\w+(?=\[))?" + _callee, args)
        if not inner:
            return 0
        return _indirect(_kind_of(inner), args[inner.end():])

    def _double_wrapped_count(m):
        args, _end = _args_from(m.end())
        inner = re.match(
            _CALL_GAP + r"(?:\(" + _CALL_GAP + r")*(?:\w+"
            + _CALL_GAP + r"(?:\?\.|\.)" + _CALL_GAP
            + r"|\w+(?=\[))?" + _callee, args)
        if not inner:
            return 0
        rest = args[inner.end():].lstrip().lstrip(")").lstrip()
        if rest.startswith(","):
            rest = rest[1:].lstrip()
        if (m.group("douter") or m.group("douterb")) == "call":
            rest = _skip_this_arg(rest)
        return _indirect(_kind_of(inner), rest)

    for _callee61, _counter61, _mirror61 in (
            (_indirect_wrapped, _indirect_wrapped_count, "paren"),
            (_reflect_wrapped, _reflect_wrapped_count, None),
            (_double_wrapped, _double_wrapped_count, "always")):
        for m in re.finditer(
                r"\(" + _cond + r"\?(?!\.)" + _CALL_GAP
                + _branch_open + _callee61 + _CALL_GAP + r"\)*"
                + _CALL_GAP + r":(?P<rest>[^;]*?)\)" + _tail,
                entry_src):
            if _other_branch_counted(m.group("rest"), ""):
                continue
            count += _counter61(m)
        for m in re.finditer(
                r"\(" + _CALL_GAP + _branch_open + _callee61
                + _CALL_GAP + r"(?P<closers>\)*)" + _CALL_GAP
                + r"(?:\|\||\?\?|&&)(?P<rest>[^;]*?)\)" + _tail,
                entry_src):
            if m.group("closers") and _inner_branch_paren(
                    m.start()):
                continue
            if _other_branch_counted(m.group("rest"), ""):
                continue
            count += _counter61(m)
        for m in re.finditer(
                r"\(\(*(?P<prefix>[^;]*?)(?:\|\||\?\?|&&)"
                + _CALL_GAP + _branch_open + _callee61
                + _CALL_GAP + r"\)*" + _CALL_GAP
                + r"(?:\|\||\?\?|&&)(?P<rest>[^;]*?)\)\)*"
                + _tail, entry_src):
            if re.search(_wrapped, m.group("prefix")):
                continue
            if re.search(_wrapped + _CALL_GAP + r"$",
                          m.group("rest").strip()
                          .rstrip(")").strip()):
                continue
            count += _counter61(m)
        if _mirror61 is None:
            continue
        for pattern in (
                r"\(" + _cond + r"\?(?!\.)(?P<prefix>[^;]*?):"
                + _CALL_GAP + r"(?P<open>" + _branch_open + r")"
                + _callee61 + _CALL_GAP + r"(?P<close>\)+)"
                + _tail,
                r"\((?P<prefix>[^;]*?)(?:\|\||\?\?|&&)"
                + _CALL_GAP + r"(?P<open>" + _branch_open + r")"
                + _callee61 + _CALL_GAP + r"(?P<close>\)+)"
                + _tail):
            for m in re.finditer(pattern, entry_src):
                if _mirror61 == "paren" and "(" not in m.group(
                        "open") and len(m.group("close")) < 2:
                    continue
                if re.fullmatch(
                        _wrapped,
                        m.group("prefix").strip()
                        .strip("()").strip()):
                    continue
                count += _counter61(m)
    # cluster62: an immediately-invoked function returning
    # the pull callee -- (() => require)()('./x'),
    # (() => { return require.context; })()(...),
    # (function () { return define; })()([...]),
    # (() => createRequire(url))()('./x') -- pulls exactly
    # like the bare callee call, but no pattern knew a callee
    # behind a return and all read 0. An async arrow returns
    # a promise, not the callee, and stays uncounted; lazy
    # context / non-eager glob / factory-only define stay
    # uncounted through _indirect.
    for m in re.finditer(
            r"\(" + _CALL_GAP
            + r"(?:\(\s*\)" + _CALL_GAP + r"=>"
            + r"|function(?:\s+[\w$]+)?\s*\(\s*\))"
            + _CALL_GAP + r"(?:\{" + _CALL_GAP + r"return\b"
            + _CALL_GAP + r")?"
            + r"(?:(?P<iife_factory>createRequire)"
            + _CALL_GAP + r"\(|(?:\w+" + _CALL_GAP
            + r"(?:\?\.|\.)" + _CALL_GAP
            + r"|\w+(?=\[))?" + _callee + r")",
            entry_src):
        pos = m.end()
        if m.group("iife_factory"):
            _fargs, pos = _args_from(pos)
            kind = "require"
        else:
            kind = _kind_of(m) or "register"
        tail = re.match(
            _CALL_GAP + r";?" + _CALL_GAP + r"\}?" + _CALL_GAP
            + r"\)" + _CALL_GAP + r"(?:\?\." + _CALL_GAP
            + r")?\(\s*\)" + _CALL_GAP
            + r"(?:\?\." + _CALL_GAP + r")?\(",
            entry_src[pos:])
        if not tail:
            continue
        args, _end = _args_from(pos + tail.end())
        count += _indirect(kind, args)
    # cluster63: a callee taken straight out of a container
    # literal -- [require][0]('./x'), [g, require][1]('./x'),
    # ({r: require}).r('./x'), ({f: () => require}).f()('./x')
    # -- and IIFE variants the cluster62 loop did not know:
    # a default parameter ((r = require) => r)()('./x'), a
    # parenthesised return (() => (require))()('./x'), and a
    # conditional/logical return (() => a ? require : g)()
    # ('./x') / (() => require || g)()('./x'). All pull
    # exactly like the bare callee and read 0. The array
    # index must name the callee's own slot; lazy context /
    # non-eager glob / factory-only define stay uncounted
    # through _indirect. Object.values/Map.get extraction
    # and alias assignment stay recorded exclusions.
    _qual = (r"(?:\w+" + _CALL_GAP + r"(?:\?\.|\.)"
             + _CALL_GAP + r"|\w+(?=\[))?")
    _heads = (
        (r"\[(?P<prefix>(?:[^\[\],]*,)*)" + _CALL_GAP
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "array"),
        (r"\(\{" + _CALL_GAP + r"(?P<key>[\w$]+)" + _CALL_GAP
         + r":" + _CALL_GAP
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "object"),
        (r"\(\{" + _CALL_GAP + r"(?P<key>[\w$]+)" + _CALL_GAP
         + r":" + _CALL_GAP + r"\(\s*\)" + _CALL_GAP + r"=>"
         + _CALL_GAP
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "method"),
        (r"\(\(\s*[\w$]+" + _CALL_GAP + r"=" + _CALL_GAP
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "default"),
        (r"\(\(\s*\)" + _CALL_GAP + r"=>"
         + _CALL_GAP + r"(?:\{" + _CALL_GAP + r"return\b"
         + _CALL_GAP + r")?\(+" + _CALL_GAP
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "paren"),
        (r"\(\(\s*\)" + _CALL_GAP + r"=>"
         + _CALL_GAP + r"(?P<cprefix>[^;()]*?(?:\?[^;()]*?:"
         + r"|\?|:|\|\||&&|\?\?)" + _CALL_GAP + r")?"
         + r"(?:(?P<factory>createRequire)" + _CALL_GAP + r"\(|"
         + _qual + _callee + r")", "cond"),
    )
    for _head, _form in _heads:
        for m in re.finditer(_head, entry_src):
            pos = m.end()
            if m.group("factory"):
                _fargs, pos = _args_from(pos)
                kind = "require"
            else:
                kind = _kind_of(m) or "register"
            if _form == "array":
                tail = re.match(
                    _CALL_GAP + r"(?:,[^\]]*)?\]" + _CALL_GAP
                    + r"\[\s*(\d+)\s*\]" + _CALL_GAP
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[pos:])
                if not tail or int(tail.group(1)) != \
                        m.group("prefix").count(","):
                    continue
            elif _form in ("object", "method"):
                _key = re.escape(m.group("key"))
                tail = re.match(
                    _CALL_GAP + r"\}\)" + _CALL_GAP
                    + r"(?:\." + _CALL_GAP + _key + r"\b"
                    + r"|\[\s*['\"]" + _key + r"['\"]\s*\])"
                    + _CALL_GAP
                    + (r"\(\s*\)" + _CALL_GAP
                       if _form == "method" else r"")
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[pos:])
                if not tail:
                    continue
            elif _form == "default":
                tail = re.match(
                    _CALL_GAP + r"\)" + _CALL_GAP + r"=>"
                    + _CALL_GAP + r"(?:\{" + _CALL_GAP
                    + r"return\b" + _CALL_GAP + r")?[\w$]+"
                    + _CALL_GAP + r";?" + _CALL_GAP + r"\}?"
                    + _CALL_GAP + r"\)" + _CALL_GAP
                    + r"\(\s*\)" + _CALL_GAP
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[pos:])
                if not tail:
                    continue
            elif _form == "paren":
                tail = re.match(
                    _CALL_GAP + r"\)+" + _CALL_GAP + r";?"
                    + _CALL_GAP + r"\}?" + _CALL_GAP + r"\)"
                    + _CALL_GAP + r"\(\s*\)" + _CALL_GAP
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[pos:])
                if not tail:
                    continue
            else:  # cond: needs a branch prefix or suffix
                tail = re.match(
                    _CALL_GAP
                    + r"(?P<csuffix>(?:\|\||&&|\?\?|:)"
                    + r"[^;()]*?)?" + _CALL_GAP + r"\)"
                    + _CALL_GAP + r"\(\s*\)" + _CALL_GAP
                    + r"(?:\?\." + _CALL_GAP + r")?\(",
                    entry_src[pos:])
                if not tail or not (m.group("cprefix")
                                    or tail.group("csuffix")):
                    continue
            args, _end = _args_from(pos + tail.end())
            count += _indirect(kind, args)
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
