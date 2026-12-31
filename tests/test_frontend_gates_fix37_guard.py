"""fix37 守卫：JS 标记串（insertAdjacentHTML/innerHTML/outerHTML/
DOMParser）、registerProtocolHandler/PresentationRequest 页面、
Notification icon/image/badge、cache.add/addAll 与
precacheAndRoute 预缓存、按名脚本加载器、pdfjsLib/hls、
JSON-LD @context、SMIL animate 全引用属性、param base、
manifest side_panel/serviceworker 本地悬空。"""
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


def _tree(base: Path, html: str, files=None, manifest_extra=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    manifest = {"start_url": "/ui2/", "scope": "/ui2/",
                "icons": [{"src": "icons/icon-192.png"}]}
    if manifest_extra:
        manifest.update(manifest_extra)
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"page.html": b"x", "pic.png": b"x", "mod.js": b"x",
              "style.css": b"x", "doc.pdf": b"x", "ctx.jsonld": b"x",
              "stream.m3u8": b"x", "sw.js": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        "<script>el.insertAdjacentHTML('beforeend',"
        "'<img src=\"pic.png\">');"
        "el.innerHTML = '<img src=\"pic.png\">';"
        "el.outerHTML = '<img src=\"pic.png\">';"
        "new DOMParser().parseFromString("
        "'<img src=\"pic.png\">', 'text/html');"
        "navigator.registerProtocolHandler('web+x', 'page.html');"
        "new PresentationRequest(['page.html']);"
        "new Notification('t', {icon: 'pic.png'});"
        "reg.showNotification('t', {badge: 'pic.png'});"
        "cache.add('mod.js'); cache.addAll(['mod.js', 'style.css']);"
        "precacheAndRoute([{url: 'mod.js', revision: '1'}]);"
        "importShim('./mod.js'); $.getScript('mod.js');"
        "loadjs(['mod.js']); loadScript('mod.js');"
        "head.load('mod.js'); Modernizr.load('mod.js');"
        "$LAB.script('mod.js'); yepnope({load: 'mod.js'});"
        "Basket.require({url: 'mod.js'});"
        "pdfjsLib.getDocument({url: 'doc.pdf'});"
        "hls.loadSource('stream.m3u8');"
        'fetch("./api/items");</script>'
        '<script type="application/ld+json">'
        '{"@context": ["https://schema.org", "ctx.jsonld"]}</script>'
        '<svg><animate attributeName="poster" to="pic.png"/></svg>')
    ui2 = _tree(tmp_path, html, GOOD_FILES, {
        "side_panel": {"default_path": "page.html"},
        "serviceworker": {"src": "sw.js", "scope": "/ui2/"}})
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        "<script>el.insertAdjacentHTML('beforeend',"
        "'<img src=\"gone.png\">')</script>",
        "<script>el.innerHTML = '<img src=\"gone.png\">'</script>",
        "<script>el.outerHTML = '<img src=\"gone.png\">'</script>",
        "<script>new DOMParser().parseFromString("
        "'<img src=\"gone.png\">', 'text/html')</script>",
        "<script>navigator.registerProtocolHandler("
        "'web+x', 'gone.html')</script>",
        "<script>new PresentationRequest('gone.html')</script>",
        "<script>new Notification('t', {icon: 'gone.png'})</script>",
        "<script>reg.showNotification('t', "
        "{image: 'gone.png'})</script>",
        "<script>cache.add('gone.js')</script>",
        "<script>cache.addAll(['gone.js'])</script>",
        "<script>precacheAndRoute([{url: 'gone.js'}])</script>",
        "<script>importShim('./gone.js')</script>",
        "<script>$.getScript('gone.js')</script>",
        "<script>loadjs('gone.js')</script>",
        "<script>loadScript('gone.js')</script>",
        "<script>head.load('gone.js')</script>",
        "<script>Modernizr.load('gone.js')</script>",
        "<script>$LAB.script('gone.js')</script>",
        "<script>yepnope({load: 'gone.js'})</script>",
        "<script>Basket.require({url: 'gone.js'})</script>",
        "<script>pdfjsLib.getDocument('gone.pdf')</script>",
        "<script>hls.loadSource('gone.m3u8')</script>",
        '<script type="application/ld+json">'
        '{"@context": "gone.jsonld"}</script>',
        '<svg><animate attributeName="poster" to="gone.png"/></svg>',
        '<object><param name="base" value="gone-dir/"></object>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / str(i), BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert problems, form
    for i, extra in enumerate([
            {"side_panel": {"default_path": "gone.html"}},
            {"serviceworker": {"src": "gone.js"}}]):
        ui2 = _tree(tmp_path / f"m{i}", BASE, GOOD_FILES, extra)
        assert guard.check_ui2(ui2), extra
