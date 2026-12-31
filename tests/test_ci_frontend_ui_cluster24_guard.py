"""cluster24: base/frame/SVG/network external loads must count.

_external_load_count counted script/link/media/dynamic-import
forms, but <base href="//cdn/"> (repoints every relative load
off-origin while each src still reads local), <frame> src,
SVG <image>/<use> href, link imagesrcset, and the network APIs
fetch/XHR/WebSocket/EventSource/sendBeacon all loaded external
resources at a measured 0 against the 0 external budget. A CJS
require() in entry.ts likewise bundled a module uncounted
against the entry static-import budget.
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


def test_external_load_forms_count():
    fg = _module()
    cases = [
        '<base href="//cdn.example/">',
        '<frame src="https://cdn.example/f.html">',
        '<svg><image href="//cdn.example/i.png"/></svg>',
        '<svg><use xlink:href="https://cdn.example/s.svg#x"/></svg>',
        '<link rel="preload" as="image" '
        'imagesrcset="//cdn.example/i.png 1x">',
        'fetch("https://api.example.com/data")',
        'xhr.open("GET", "//api.example.com/x")',
        'new WebSocket("wss://rt.example.com/ws")',
        'new EventSource("https://rt.example.com/ev")',
        'navigator.sendBeacon("//t.example.com/b", d)',
    ]
    for case in cases:
        assert fg._external_load_count(case) == 1, case


def test_same_origin_and_navigation_stay_uncounted():
    fg = _module()
    for case in [
            'fetch("/v1/local")',
            'xhr.open("GET", "/v1/local")',
            'new WebSocket("/ws")',
            '<base href="./">',
            '<a href="https://example.com">nav</a>',
            '<img srcset="/a.png 1x">']:
        assert fg._external_load_count(case) == 0, case


def test_entry_require_counts_once():
    fg = _module()
    src = ('const h = require("./heavy");\n'
           'import "./a";\n'
           'import x = require("./b");\n')
    assert fg._entry_static_imports(src) == 3
