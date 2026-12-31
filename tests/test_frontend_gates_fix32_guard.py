"""fix32 守卫：护栏本地引用补形（base/srcdoc/importmap/manifest/legacy/CSS）。"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_frontend_guardrails",
        ROOT / "scripts" / "check_frontend_guardrails.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tree(base: Path, html: str, manifest=None, files=None,
          manname="manifest.webmanifest") -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    if manifest is not None:
        (ui2 / manname).write_text(
            manifest if isinstance(manifest, str)
            else json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


GOOD_MANIFEST = {
    "start_url": "/ui2/", "scope": "/ui2/",
    "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}],
    "file_handlers": [{"action": "/ui2/",
                       "icons": [{"src": "icons/icon-192.png"}]}],
    "protocol_handlers": [{"protocol": "web+jarvis",
                           "url": "index.html?u=%s"}],
    "edge_side_panel": {"default_path": "index.html"},
    "note_taking": {"new_note_url": "/ui2/"},
}
GOOD_HTML = (
    '<link rel="manifest" href="manifest.json">'
    '<base href="sub/">'
    '<img src="a.png" dynsrc="a.png">'
    '<a href="sub2/">dir</a>'
    '<applet codebase="deep/" code="A.class"></applet>'
    '<iframe srcdoc="&lt;img src=&quot;../icons/icon-192.png&quot;&gt;">'
    '</iframe>'
    '<script type="importmap">{"imports":{"x":"./mod.js"}}</script>'
    '<script type="speculationrules">'
    '{"prerender":[{"urls":["../index.html"]}]}</script>'
    '<script type="module">import "./mod.js"; import "react";'
    '</script>'
    '<style>@import "a.css";'
    '.x{background:image-set("a.png" 1x)}'
    '.y{background:image("a.png")}</style>')
GOOD_FILES = {"sub/a.png": b"x", "sub/mod.js": b"x",
              "sub/deep/A.class": b"x", "sub/sub2/keep.txt": b"x",
              "sub/a.css": b".a{background:url(../icons/icon-192.png)}"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    ui2 = _tree(tmp_path, GOOD_HTML, GOOD_MANIFEST, GOOD_FILES,
                manname="manifest.json")
    assert guard.check_ui2(ui2) == []
    # 外链 base：其后相对引用解析到树外，不误报本地悬空
    ui2 = _tree(tmp_path / "ext",
                '<link rel="manifest" href="manifest.webmanifest">'
                '<base href="https://cdn.example/assets/">'
                '<img src="whatever.png">',
                GOOD_MANIFEST)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    base = '<link rel="manifest" href="manifest.webmanifest">'
    forms = [
        '<base href="sub/"><img src="gone.png">',
        '<img dynsrc="gone.mp4">',
        '<img lowsrc="gone.jpg">',
        '<applet codebase="sub/" code="Gone.class"></applet>',
        '<object archive="gone.jar"></object>',
        '<object><param name="movie" value="gone.swf"></object>',
        '<menuitem icon="gone.png"></menuitem>',
        '<head profile="gone-profile"></head>',
        '<style>.x{background:image-set("gone.png" 1x)}</style>',
        '<style>.x{background:image("gone.png")}</style>',
        '<style>.x{background:u\\72l(gone.png)}</style>',
        '<iframe srcdoc="&lt;img src=&quot;gone.png&quot;&gt;">'
        '</iframe>',
        '<script type="importmap">'
        '{"imports":{"x":"./gone.js"}}</script>',
        '<script type="speculationrules">'
        '{"prerender":[{"urls":["gone.html"]}]}</script>',
        '<script type="module">import "./gone.js";</script>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", base + form, GOOD_MANIFEST,
                    {"sub/keep.txt": b"x"})
        problems = guard.check_ui2(ui2)
        assert any("gone" in p.lower() for p in problems), \
            (form, problems)
    # style 块 @import 链内层引用悬空
    ui2 = _tree(tmp_path / "chain",
                base + '<style>@import "a.css";</style>',
                GOOD_MANIFEST,
                {"a.css": b".x{background:url(gone.png)}"})
    assert any("gone.png" in p for p in guard.check_ui2(ui2))
    # rel=manifest 不限扩展名：manifest.json 图标悬空真拦
    bad = json.loads(json.dumps(GOOD_MANIFEST))
    bad["icons"] = [{"src": "icons/gone.png"}]
    ui2 = _tree(tmp_path / "manjson",
                '<link rel="manifest" href="manifest.json">',
                bad, manname="manifest.json")
    assert any("icons/gone.png" in p for p in guard.check_ui2(ui2))
    # manifest 页面引用族悬空
    bad = json.loads(json.dumps(GOOD_MANIFEST))
    bad["file_handlers"][0]["action"] = "gone-open.html"
    bad["protocol_handlers"][0]["url"] = "gone.html?u=%s"
    bad["edge_side_panel"]["default_path"] = "gone-panel.html"
    bad["note_taking"]["new_note_url"] = "gone-note.html"
    ui2 = _tree(tmp_path / "manpages", base, bad)
    problems = guard.check_ui2(ui2)
    for name in ("gone-open.html", "gone.html", "gone-panel.html",
                 "gone-note.html"):
        assert any(name in p for p in problems), problems
