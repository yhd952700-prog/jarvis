"""fix23: navigation / attribute-API external forms.

fix20-22 and cluster23-27 counted dynamic and static import,
fetch, form action, meta refresh, importmap and entity scheme
letters, but setAttributeNS / setAttribute('xlink:href'|'data'),
.data assignment, literal location.assign/replace, location =
and window.open navigation, JSON "url": precache entries, CSS
image() bare strings, SVG mpath/color-profile, object
codebase/archive, applet and <html manifest> all measured 0
against the 0 external budget. Entity-encoded leading space /
named entities (&#32;https://, https&colon;//,
https:&bsol;&bsol;) likewise. Entry export-from with a comment
gap also pulled a heavy module uncounted. Local forms and
<a href> navigation stay uncounted.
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


def test_external_html_attribute_forms_counted(tmp_path):
    mod = _module()
    forms = [
        '<img src="https&colon;//cdn.example.com/x.png">',
        '<img src="&#32;https://cdn.example.com/x.png">',
        r'<img src="https:&bsol;&bsol;cdn.example.com/x.png">',
        '<mpath xlink:href="https://cdn.example.com/x.svg#p"/>',
        '<color-profile src="https://cdn.example.com/x.icc"/>',
        '<object codebase="https://cdn.example.com/"></object>',
        '<object archive="https://cdn.example.com/x.jar"></object>',
        '<applet codebase="https://cdn.example.com/"></applet>',
        '<html manifest="https://cdn.example.com/x.appcache">',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] == 1, form


def test_external_js_module_and_navigation_forms_counted(tmp_path):
    mod = _module()
    js = ('el.setAttributeNS(null,"href","https://cdn.example.com/a.svg");'
          "el.setAttribute('xlink:href','https://cdn.example.com/b.svg');"
          "el.setAttribute('data','https://cdn.example.com/c.swf');"
          'obj.data="https://cdn.example.com/d.swf";'
          'location.assign("https://evil.example.com/");'
          'window.location.replace("https://evil.example.com/2");'
          'location = "https://evil.example.com/3";'
          'window.open("https://evil.example.com/4");'
          'var precache={"url":"https://cdn.example.com/e.js"};'
          'var css="background:image(' + "'https://cdn.example.com/f.png'" + ')";')
    measured = _measure(mod, tmp_path, "", asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 10


def test_local_forms_not_counted_and_entry_comment_gaps(tmp_path):
    mod = _module()
    html = ('<img src="/local.png">'
            '<a href="https://example.com/page">go</a>'
            '<object data="/local.swf"></object>')
    js = ('import x from "./local.js";'
          'export {x} from "./local.js";'
          'el.setAttributeNS(null,"href","/a.svg");'
          'location.assign("/v1/home");'
          'window.open("/help");'
          'window.openRoutinesPage();'
          'var precache={"url":"/e.js"};')
    measured = _measure(mod, tmp_path, html, asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 0
    assert mod._entry_static_imports(
        'export {x} /*c*/ from "./heavy";') == 1
    assert mod._entry_static_imports(
        'import type {x} from "./heavy";') == 0
