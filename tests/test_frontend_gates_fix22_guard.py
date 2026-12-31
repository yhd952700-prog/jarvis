"""fix22: browser-normalized external load forms must count.

cluster25/26 counted backslash URLs, background=, new Audio(),
addModule, meta-refresh url= and importmap/speculationrules, but
tab-split schemes (ht<TAB>tps://, ht&#9;tps:// -- browsers strip
tab/CR/LF anywhere in a URL), the bare-URL meta-refresh form
(content="0; https://...") and comment-gapped calls
(fetch /*x*/ ("https://...")) still measured 0 against the 0
external budget. Local forms, <a href> navigation, description
meta and JS regex literals stay uncounted.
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


def test_external_html_normalized_forms_counted(tmp_path):
    mod = _module()
    forms = [
        '<script src="ht&#9;tps://cdn.example.com/x.js"></script>',
        '<script src="ht\ttps://cdn.example.com/x.js"></script>',
        '<meta http-equiv="refresh"'
        ' content="0; url=https://evil.example.com/">',
        '<meta content="0;url=//evil.example.com/"'
        ' http-equiv="refresh">',
        '<script type="importmap">'
        '{"imports":{"x":"https://cdn.example.com/x.js"}}</script>',
        '<script type="speculationrules">'
        '{"prerender":[{"urls":["https://evil.example.com/"]}]}'
        '</script>',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] == 1, form


def test_external_js_normalized_forms_in_assets_counted(tmp_path):
    mod = _module()
    js = ('import/*x*/("https://cdn.example.com/x.js");'
          'fetch /*x*/ ("https://api.example.com/x");'
          'new Worker /*x*/ ("//cdn.example.com/w.js");')
    measured = _measure(mod, tmp_path, "", asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 3


def test_local_normalized_forms_not_counted(tmp_path):
    mod = _module()
    html = ('<img src="/local.png">'
            '<a href="https://example.com/page">go</a>'
            '<meta name="description"'
            ' content="see https://example.com/docs">'
            '<meta http-equiv="refresh" content="5">'
            '<script type="importmap">'
            '{"imports":{"x":"/x.js"}}</script>')
    js = ('new Audio("/a.mp3");'
          'CSS.paintWorklet.addModule("/w.js");'
          'var p = "C:\\\\Users\\\\x";'
          'var r = /https?:\\/\\//;'
          'fetch /*x*/ ("/v1/x");')
    measured = _measure(mod, tmp_path, html, asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 0
