"""fix21: external connection/submission forms must count.

fix20 counted media/embed/dynamic-import/Worker/CSS-url loads, but
<base href> (rebases every relative load), <form action>, ping
beacons, unquoted/imagesrcset candidates, fetch/WebSocket/
EventSource/sendBeacon/XHR-open/importScripts/Request literals and
.src/.href assignment or setAttribute all measured 0 against the 0
external budget. Local/relative forms and <a href> navigation stay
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


def _measure(mod, tmp_path, html, asset_js="x"):
    root = tmp_path
    (root / "ui2-clean" / "assets").mkdir(parents=True, exist_ok=True)
    (root / "ui2-clean" / "icons").mkdir(parents=True, exist_ok=True)
    (root / "frontend" / "src" / "workbench").mkdir(parents=True,
                                                    exist_ok=True)
    (root / "ui2-clean" / "assets" / "x.js").write_text(asset_js)
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (root / "ui2-clean" / "icons" / name).write_bytes(b"x")
    (root / "frontend" / "src" / "workbench" / "entry.ts").write_text("")
    (root / "ui2-workbench" / "rig").mkdir(parents=True, exist_ok=True)
    (root / "ui2-workbench" / "sw.js").write_text("x")
    (root / "ui2-workbench" / "rig" / "x.bin").write_bytes(b"x")
    # measure_budget fail-closed on missing PWA manifests /
    # twin index (cluster26/43): fixture must carry them.
    for tree in ("ui2-clean", "ui2-workbench"):
        (root / tree / "manifest.webmanifest").write_text("{}")
    (root / "ui2-workbench" / "index.html").write_text("<html></html>")
    (root / "ui2-clean" / "index.html").write_text(
        html + mod.ISLANDS_START + mod.ISLANDS_END, encoding="utf-8")
    return mod.measure_budget(root)


def test_external_html_connection_forms_counted(tmp_path):
    mod = _module()
    forms = [
        '<base href="https://cdn.example.com/">',
        '<form action="https://evil.example.com/collect"></form>',
        '<a ping="https://tracker.example.com/p" href="/x">x</a>',
        '<img srcset=//cdn.example.com/x.png>',
        '<link rel="preload" as="image"'
        ' imagesrcset="https://cdn.example.com/x.png 1x">',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] == 1, form


def test_external_js_connection_forms_in_assets_counted(tmp_path):
    mod = _module()
    js = ('fetch("https://api.example.com/x");'
          'new WebSocket("wss://rt.example.com/ws");'
          'new EventSource("https://rt.example.com/s");'
          'navigator.sendBeacon("https://t.example.com/b", d);'
          'xhr.open("GET", "https://api.example.com/x");'
          'importScripts("https://cdn.example.com/w.js");'
          'el.src = "https://cdn.example.com/x.js";'
          "el.setAttribute('href', 'https://cdn.example.com/x.css');"
          'new Request("https://api.example.com/x");')
    measured = _measure(mod, tmp_path, "", asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 9


def test_local_connection_forms_not_counted(tmp_path):
    mod = _module()
    html = ('<base href="/">'
            '<form action="/v1/collect"></form>'
            '<a href="https://example.com/page">go</a>'
            '<img srcset="a.png 1x, b.png 2x">')
    js = ('fetch("/v1/x");fetch(apiBase + "/v1/y");'
          'new WebSocket("/ws");new EventSource("/v1/events");'
          'navigator.sendBeacon("/v1/b", d);'
          'xhr.open("GET", "/v1/x");importScripts("./w.js");'
          'el.src = "./x.js";'
          "el.setAttribute('src', './x.js');"
          'if (el.src == "https://cdn.example.com/x.js") {}')
    measured = _measure(mod, tmp_path, html, asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 0
