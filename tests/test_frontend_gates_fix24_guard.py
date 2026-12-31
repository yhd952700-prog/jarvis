"""fix24: comment-gap / bracket-call / escape / SMIL / cache forms.

fix20-23 and cluster23-29 counted the dotted, single-comment and
semicolon-entity forms, but fetch with two block comments or a
line comment before the paren, window["open"] /
navigator["sendBeacon"] / serviceWorker["register"] bracket
calls, SMIL <animate>/<set> retargeting href/src, Cache.addAll
external entries, CSS url() with a comment gap, \\u{68} brace
escapes, CSS escapes (\\68 ttps, https\\3a//) and entities
without the semicolon (&#58//, &colon//, &#104ttps) all measured
0 against the 0 external budget. Entry import/*c*/x binding,
export with a line-comment gap and require with a line/multiple
comment gap likewise pulled uncounted. Bare .add() (Set/Map),
string-concat/template-expression schemes and generic
defineProperty/Reflect forms stay uncounted (ambiguous), local
forms stay uncounted.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
B = chr(92)


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _measure(mod, tmp_path, html, asset_js="x", entry_src=""):
    root = tmp_path
    (root / "ui2-clean" / "assets").mkdir(parents=True, exist_ok=True)
    (root / "ui2-clean" / "icons").mkdir(parents=True, exist_ok=True)
    (root / "frontend" / "src" / "workbench").mkdir(parents=True,
                                                    exist_ok=True)
    (root / "ui2-clean" / "assets" / "x.js").write_text(asset_js)
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (root / "ui2-clean" / "icons" / name).write_bytes(b"x")
    (root / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        entry_src)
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


def test_comment_gap_bracket_smil_cache_forms_counted(tmp_path):
    mod = _module()
    js = ('fetch /*a*/ /*b*/ ("https://cdn.example.com/a");'
          'fetch //x\n("https://cdn.example.com/b");'
          'window["open"]("https://evil.example.com/");'
          'navigator["sendBeacon"]("https://cdn.example.com/c");'
          'navigator.serviceWorker["register"]'
          '("https://cdn.example.com/sw.js");'
          'cache.addAll(["https://cdn.example.com/d",'
          '"https://cdn.example.com/e","/local"]);')
    html = ('<image><animate attributeName="href" '
            'values="a.png;https://cdn.example.com/f.png"/></image>'
            '<img><set attributeName="src" '
            'to="https://cdn.example.com/g.png"/>')
    measured = _measure(mod, tmp_path, html, asset_js=js)
    assert measured["external_script_or_style_refs_max"] == 9


def test_escape_and_semicolonless_entity_forms_counted(tmp_path):
    mod = _module()
    forms = [
        '<img src="https&#58//cdn.example.com/a.png">',
        '<img src="https:&#47&#47cdn.example.com/b.png">',
        '<img src="https&colon//cdn.example.com/c.png">',
        '<img src="&#104ttps://cdn.example.com/d.png">',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] == 1, form
    asset = ('fetch("' + B + 'u{68}ttps://cdn.example.com/e");'
             'a{background:url(https' + B + '3a//cdn.example.com/f.png)}'
             '@import "' + B + '68 ttps://cdn.example.com/g.css";'
             'b{background:url(/*c*/"https://cdn.example.com/h.png")}'
             'c{background:url(/*c*/https://cdn.example.com/i.png)}')
    measured = _measure(mod, tmp_path, "", asset_js=asset)
    assert measured["external_script_or_style_refs_max"] == 5


def test_entry_comment_forms_and_locals(tmp_path):
    mod = _module()
    entry = ('import/*c*/x from "./a";\n'
             'export //x\n* from "./b";\n'
             'const c = require //x\n("./c");\n'
             'const d = require /*a*/ /*b*/ ("./d");\n'
             'import type {X} from "./e";\n'
             'export type {Y} from "./f";\n')
    js = ('fetch("/v1/local");el["src"]="/local.png";'
          'cache.addAll(["/local.js"]);s.add("https://example.com/doc");')
    measured = _measure(mod, tmp_path, '<img src="/local.png">',
                        asset_js=js, entry_src=entry)
    assert measured["entry_static_imports_max"] == 4
    assert measured["external_script_or_style_refs_max"] == 0
