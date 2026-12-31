"""fix29: logical/compound assignment / scheme-only literal with
slashes left to runtime / CSS identifier escapes in url() and
@import / JS octal string escapes / String.raw tagged URL /
fencedframe+webview tags / Reflect.defineProperty, qualified
Reflect.construct and Reflect.apply(window.open) / HTTP clients
by name (ofetch/wretch/redaxios) /
destructuring assignment of a loading property.

fix20-28 and cluster23-32 counted plain assignment, the
https:// scheme-only literal, literal url(/@import spellings,
quoted/bracket/dotted load forms and axios/ky by name, but
img.src ||= ..., el['src'] ??= ..., location.href ||= ...,
img.srcset ||= ..., fetch('https:' + host), fetch(`https:${host}`),
u\\72l(https://...), @\\69mport 'https://...',
fetch('\\150ttps://...'), fetch(String.raw`https://...`),
<fencedframe>/<webview> src, Reflect.defineProperty(img, 'src',
{value: ...}), Reflect.construct(window.Worker, [...]),
Reflect.apply(window.open, window, [...]), ofetch/wretch/
redaxios by name (got/superagent/undici already counted by
cluster33) and [img.src] = ['https://...']
all measured 0 against the 0 external budget. Local forms, a
bare scheme string built for display and navigation stay
uncounted.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_logical_and_compound_assignment_counts():
    mod = _module()
    for text in (
            "img.src ||= 'https://cdn.example/a.png'",
            "img.src ??= 'https://cdn.example/a.png'",
            "el.href &&= 'https://cdn.example/x'",
            "img.src += 'https://cdn.example/a.png'",
            "el['src'] ||= 'https://cdn.example/a.png'",
            "img['srcset'] ||= 'https://cdn.example/a.png 1x'",
            "img.srcset ||= 'https://cdn.example/a.png 1x'",
            "location.href ||= 'https://cdn.example/'",
            "window.location ??= 'https://cdn.example/'",
            "location ||= 'https://cdn.example/'",
            "location.hostname ||= 'cdn.example'",
            "el.classid ||= 'https://cdn.example/x'"):
        assert mod._external_load_count(text) == 1, text


def test_scheme_only_literal_slashes_at_runtime_counts():
    mod = _module()
    for text in (
            "fetch('https:'+host+'/x')",
            "fetch('https:/'+host+'/x')",
            "fetch(`https:${host}/x`)",
            "el.src='https:'.concat(host)",
            "new WebSocket('wss:'+host)",
            "new WebSocket(`wss:${host}`)"):
        assert mod._external_load_count(text) == 1, text


def test_css_identifier_escapes_count():
    mod = _module()
    for text in (
            r"a{background:u\72l(https://cdn.example/a.png)}",
            r"a{background:\75rl(https://cdn.example/a.png)}",
            r"a{background:ur\6c(https://cdn.example/a.png)}",
            r"@\69mport 'https://cdn.example/x.css';",
            r"@i\6dport 'https://cdn.example/x.css';"):
        assert mod._external_load_count(text) == 1, text


def test_js_octal_escapes_and_string_raw_count():
    mod = _module()
    for text in (
            r"fetch('\150ttps://cdn.example/x')",
            r"fetch('https\72//cdn.example/x')",
            "fetch(String.raw`https://cdn.example/x`)",
            "img.src = String.raw`https://cdn.example/a.png`",
            "el.setAttribute('src', String.raw`https://cdn.example/a.png`)",
            "new Worker(String.raw`https://cdn.example/w.js`)"):
        assert mod._external_load_count(text) == 1, text


def test_indirect_and_named_client_forms_count():
    mod = _module()
    for text in (
            "<fencedframe src='https://cdn.example/'></fencedframe>",
            "<webview src='https://cdn.example/'></webview>",
            "Reflect.defineProperty(img,'src',"
            "{value:'https://cdn.example/a.png'})",
            "Reflect.construct(window.Worker,"
            "['https://cdn.example/w.js'])",
            "Reflect.construct(globalThis['Worker'],"
            "['https://cdn.example/w.js'])",
            "Reflect.apply(window.open,window,"
            "['https://cdn.example/'])",
            "Reflect.apply(navigator.sendBeacon,navigator,"
            "['https://cdn.example/x'])",
            "ofetch('https://cdn.example/x')",
            "wretch('https://cdn.example/x')",
            "redaxios('https://cdn.example/x')",
            "[img.src]=['https://cdn.example/a.png']"):
        assert mod._external_load_count(text) == 1, text


def test_local_and_display_forms_stay_uncounted():
    mod = _module()
    for text in (
            "img.src ||= '/local.png'",
            "img.srcset ||= '/local.png 1x'",
            "fetch('/v1/x')",
            "fetch('https:'+host)",
            "const s = 'https:' + host",
            "const s = String.raw`https://cdn.example/x`",
            "Object.assign(img,{alt:'https://cdn.example/a.png'})",
            "<a href='https://cdn.example/'>x</a>"):
        # fetch('https:'+host) is a load and counts; the rest do not.
        expected = 1 if text.startswith("fetch('https:'") else 0
        assert mod._external_load_count(text) == expected, text
