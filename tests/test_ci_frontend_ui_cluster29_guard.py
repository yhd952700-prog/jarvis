"""cluster29: notation/encoding load forms count as external.

Earlier clusters counted tag src/href, network APIs, form
submission, property assignment and setAttribute by literal
spelling. Still measured 0 against the 0 external budget:
special-scheme URLs with one/no slash (https:cdn.example/x --
the URL parser makes the slashes optional), bracket notation
(el['src'] = ...), comment gaps (setAttribute /*c*/ (...), new /*c*/ Worker(...),
el.src /*c*/ = ...), JS string escapes in the scheme
(fetch("\\u0068ttps://...")), a quoted ">" in an earlier
attribute (<img alt="a>b" src=...>), leading C0/space entities
the URL parser strips (src="&#1;https://..."), and export
comment gaps. Entry static-import counting likewise missed
require split across lines, export comment gaps, and
import/*c*/"./heavy" with no space after the keyword.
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


def test_notation_and_encoding_load_forms_count():
    fg = _module()
    cases = [
        '<img src="https:cdn.example/x.png">',
        '<img src="https:/cdn.example/x.png">',
        'fetch("https:cdn.example/x")',
        'new WebSocket("wss:cdn.example/x")',
        '<img src="https&colon;//cdn.example/x.png">',
        r'<img src="https:&bsol;&bsol;cdn.example/x.png">',
        "el['src'] = 'https://cdn.example/x.js'",
        'el["href"] = "https://cdn.example/x.css"',
        "v['poster'] = 'https://cdn.example/x.png'",
        "el.setAttributeNS(null, 'src', 'https://cdn.example/x.js')",
        "el.setAttribute /*c*/ ('src', 'https://cdn.example/x.js')",
        'new /*c*/ Worker("https://cdn.example/w.js")',
        'new /*c*/ Audio("https://cdn.example/a.mp3")',
        "el.src /*c*/ = 'https://cdn.example/x.js'",
        r'fetch("\u0068ttps://cdn.example/x")',
        r'fetch("\x68ttps://cdn.example/x")',
        r'fetch("https\u003a//cdn.example/x")',
        r'fetch("https:\u002f\u002fcdn.example/x")',
        'export /*c*/ {x} from "https://cdn.example/m.js"',
        'export * /*c*/ as ns from "https://cdn.example/m.js"',
        '<img alt="a>b" src="https://cdn.example/x.png">',
        '<img src="&#1;https://cdn.example/x.png">',
        '<img src="&#32;https://cdn.example/x.png">',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    fg = _module()
    cases = [
        '<img src="/x.png">',
        '<a href="https://example.com">nav</a>',
        'fetch("/v1/items")',
        "el['src'] = '/local/x.js'",
        "el['textContent'] = 'https://cdn.example/x'",
        "el.setAttributeNS(null, 'src', '/local/x.js')",
        'new /*c*/ Worker("/local/w.js")',
        '<img alt="a>b" src="/local/x.png">',
        'see https: the scheme, in prose',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 0, text


def test_entry_notation_forms_count():
    fg = _module()
    assert fg._entry_static_imports(
        'const x = require\n("./heavy")') == 1
    assert fg._entry_static_imports(
        'export /*c*/ {x} from "./heavy"') == 1
    assert fg._entry_static_imports(
        'export * /*c*/ as ns from "./heavy"') == 1
    assert fg._entry_static_imports('import/*c*/"./heavy"') == 1
    assert fg._entry_static_imports('import "./a"\nconst y = 1') == 1
    assert fg._entry_static_imports('import type {X} from "./t"') == 0
