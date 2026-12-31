"""fix31 守卫：护栏本地引用全形不悬空（script/srcset/CSS/manifest）。"""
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


def _tree(base: Path, html: str, manifest=None, files=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    if manifest is not None:
        (ui2 / "manifest.webmanifest").write_text(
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
    "screenshots": [{"src": "icons/icon-192.png"}],
    "shortcuts": [{"name": "x", "url": "/ui2/",
                   "icons": [{"src": "icons/icon-192.png"}]}],
    "file_handlers": [{"action": "/ui2/",
                       "icons": [{"src": "icons/icon-192.png"}]}],
}
GOOD_HTML = (
    '<link rel="manifest" href="manifest.webmanifest">'
    '<link rel="stylesheet" href="assets/app.css">'
    '<script src="assets/app.js"></script>'
    '<script>var s = "<img src=\\"in-js-string.png\\">";</script>'
    '<!-- <img src="in-comment.png"> -->'
    '<img srcset="icons/icon-192.png 1x, data:image/png;base64,AAAA 2x">'
    '<video poster="icons/icon-192.png"></video>'
    '<style>.x{background:url("icons/icon-192.png")}'
    '.y{background:url(data:image/svg+xml,%3Csvg%3E)}</style>'
    '<a href="#view-chat">x</a><a href="https://example.com">y</a>'
    '<blockquote cite="source.html">z</blockquote>')
GOOD_FILES = {"assets/app.js": b"x",
              "assets/app.css": b'@import "theme.css";'
                                b'.a{background:url(../icons/icon-192.png)}',
              "assets/theme.css": b".a{}"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    ui2 = _tree(tmp_path, GOOD_HTML, GOOD_MANIFEST, GOOD_FILES)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    base = '<link rel="manifest" href="manifest.webmanifest">'
    forms = [
        '<script src="assets/gone.js"></script>',
        '<img srcset="icons/icon-192.png 1x, assets/gone2x.png 2x">',
        '<link imagesrcset="assets/gone.png 1x">',
        '<video poster="assets/gone.jpg"></video>',
        '<object data="assets/gone.pdf"></object>',
        '<body background="assets/gone.jpg">',
        '<html manifest="gone.appcache">',
        '<form action="gone-submit.html"></form>',
        '<input type="submit" formaction="gone2.html">',
        '<a href="#x" ping="gone-ping">x</a>',
        '<meta http-equiv="refresh" content="0; url=offline-gone.html">',
        '<style>@font-face{src:url(assets/gone.woff2)}</style>',
        '<div style="background:url(assets/gone.png)"></div>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", base + form, GOOD_MANIFEST)
        problems = guard.check_ui2(ui2)
        assert any("gone" in p for p in problems), (form, problems)
    # 本地 CSS 的 @import/url 悬空（相对 CSS 目录解析）
    ui2 = _tree(tmp_path / "css",
                base + '<link rel="stylesheet" href="assets/app.css">',
                GOOD_MANIFEST,
                {"assets/app.css": b'@import "gone.css";'
                                   b'.a{background:url(gone.png)}'})
    problems = guard.check_ui2(ui2)
    assert any("gone.css" in p for p in problems)
    assert any("gone.png" in p for p in problems)
    # manifest screenshots/shortcuts/file_handlers 图标悬空
    bad = json.loads(json.dumps(GOOD_MANIFEST))
    bad["screenshots"] = [{"src": "shots/gone.png"}]
    bad["shortcuts"][0]["icons"] = [{"src": "icons/gone-s.png"}]
    bad["file_handlers"][0]["icons"] = [{"src": "icons/gone-f.png"}]
    ui2 = _tree(tmp_path / "man", base, bad)
    problems = guard.check_ui2(ui2)
    for name in ("shots/gone.png", "icons/gone-s.png", "icons/gone-f.png"):
        assert any(name in p for p in problems), problems
    # 零字节资产（截断构建）不算在位
    ui2 = _tree(tmp_path / "zero",
                base + '<script src="assets/empty.js"></script>',
                GOOD_MANIFEST, {"assets/empty.js": b""})
    assert any("为空文件" in p for p in guard.check_ui2(ui2))
