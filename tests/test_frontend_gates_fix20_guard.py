"""fix20: external loads beyond <script>/<link> must count.

Only script/link src/href and @import were counted, so an external
<img>/<iframe>/<video>/<source>/<embed>, <object data>, video
poster, srcset candidate, dynamic import("https://..."),
new Worker("//...") or CSS url(https://.../bg.png) shipped at a
measured 0 against the 0 external budget. Font url()s stay in the
font counter; <a href> navigation stays uncounted.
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


def test_external_media_and_embed_forms_counted(tmp_path):
    mod = _module()
    forms = [
        '<img src="https://cdn.example.com/x.png">',
        '<iframe src="//cdn.example.com/frame"></iframe>',
        '<video poster="https://cdn.example.com/p.jpg"></video>',
        '<source src="https://cdn.example.com/v.mp4">',
        '<embed src="https://cdn.example.com/e.swf">',
        '<object data="https://cdn.example.com/o.pdf"></object>',
        '<img srcset="local.png 1x, https://cdn.example.com/x2.png 2x">',
        '<style>.a{background:url(https://cdn.example.com/bg.png)}</style>',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] == 1, form


def test_external_dynamic_import_and_worker_in_assets_counted(tmp_path):
    mod = _module()
    js = ('import("https://cdn.example.com/m.js");'
          'new Worker("//cdn.example.com/w.js");'
          'new SharedWorker("https://cdn.example.com/s.js");')
    measured = _measure(mod, tmp_path, "", asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 3


def test_local_and_navigation_forms_not_counted(tmp_path):
    mod = _module()
    html = ('<a href="https://example.com/page">go</a>'
            '<img src="local.png" srcset="a.png 1x, b.png 2x">'
            '<style>.a{background:url(local.png)}'
            '@font-face{src:url(https://cdn.example.com/f.woff2)}</style>')
    measured = _measure(mod, tmp_path, html,
                        asset_js='import("./local.js");'
                                 'new Worker("./w.js");')
    # Font url() counts in the font counter only, never double-counted.
    assert measured["external_script_or_style_refs_max"] == 0
    assert measured["external_font_refs_max"] == 1
