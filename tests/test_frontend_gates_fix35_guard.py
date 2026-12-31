"""fix35 守卫：on* 处理属性/javascript: URL 内 JS 目标、引用属性
赋值全形、FontFace/Audio/importScripts、JSON-LD 媒体键、importmap
integrity、msapplication-task/notification、archive 逗号列、
manifest widgets 本地悬空。"""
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
    manifest.update(manifest_extra or {})
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"page.html": b"x", "pic.png": b"x", "a.jar": b"x",
              "b.jar": b"x", "font.woff2": b"x", "snd.mp3": b"x",
              "mod.js": b"x", "clip.mp4": b"x", "task.ico": b"x",
              "poll.xml": b"x", "widget.json": b"x",
              "widget-data.json": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        '<button onclick="location.href=\'page.html\'">x</button>'
        '<img src="pic.png" onerror="this.src=\'pic.png\'">'
        '<a href="javascript:window.open(\'page.html\')">x</a>'
        '<applet archive="a.jar,b.jar"></applet>'
        '<meta name="msapplication-task" '
        'content="name=X;action-uri=page.html;icon-uri=task.ico">'
        '<meta name="msapplication-notification" '
        'content="frequency=30;polling-uri=poll.xml">'
        '<script type="application/ld+json">'
        '{"@type":"VideoObject","contentUrl":"clip.mp4",'
        '"thumbnailUrl":"pic.png"}</script>'
        '<script type="importmap">{"imports":{},'
        '"integrity":{"./mod.js":"sha384-x"}}</script>'
        '<script>el.poster = "pic.png";'
        'el.srcset = "pic.png 1x";'
        'form.action = "page.html";'
        'el.setAttribute("poster", "pic.png");'
        "el['src'] = 'pic.png';"
        'el.setAttributeNS(null, "href", "page.html");'
        "Reflect.set(el, 'src', 'pic.png');"
        'new FontFace("F", "url(font.woff2)");'
        'new Audio("snd.mp3");'
        'importScripts("mod.js");'
        "location['assign']('page.html');"
        "window['open']('https://example.com/');"
        'fetch("./api/items");</script>')
    ui2 = _tree(tmp_path, html, GOOD_FILES, {"widgets": [{
        "name": "w", "ms_ac_template": "widget.json",
        "data": "widget-data.json",
        "icons": [{"src": "icons/icon-192.png"}]}]})
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        '<button onclick="location.href=\'gone.html\'">x</button>',
        '<img src="pic.png" onerror="this.src=\'gone.png\'">',
        '<body onload="window.open(\'gone.html\')">',
        '<a href="javascript:location.href=\'gone.html\'">x</a>',
        '<script>el.poster="gone.png"</script>',
        '<script>el.srcset="gone.png 1x"</script>',
        '<script>form.action="gone.html"</script>',
        '<script>el.setAttribute("poster","gone.png")</script>',
        "<script>el['src']='gone.png'</script>",
        '<script>el.setAttributeNS(null,"href","gone.html")</script>',
        "<script>Reflect.set(el,'src','gone.png')</script>",
        '<script>new FontFace("F","url(gone.woff2)")</script>',
        '<script>new Audio("gone.mp3")</script>',
        '<script>importScripts("gone.js")</script>',
        '<script type="application/ld+json">'
        '{"@type":"VideoObject","contentUrl":"gone.mp4"}</script>',
        '<script type="application/ld+json">'
        '{"@type":"VideoObject","thumbnailUrl":"gone.png"}</script>',
        '<script type="importmap">{"imports":{},'
        '"integrity":{"./gone.js":"sha384-x"}}</script>',
        '<meta name="msapplication-task" '
        'content="name=X;action-uri=gone.html;icon-uri=task.ico">',
        '<meta name="msapplication-notification" '
        'content="frequency=30;polling-uri=gone.xml">',
        '<applet archive="a.jar,gone.jar"></applet>',
        '<object><param name="archive" value="gone.jar"></object>',
        "<script>location['assign']('gone.html')</script>",
        "<script>window['open']('gone.html')</script>",
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert any("gone" in p for p in problems), (form, problems)
    ui2 = _tree(tmp_path / "widgets", BASE, GOOD_FILES, {"widgets": [{
        "name": "w", "ms_ac_template": "gone.json",
        "data": "gone-data.json",
        "icons": [{"src": "gone-icon.png"}]}]})
    problems = guard.check_ui2(ui2)
    assert any("gone.json" in p for p in problems), problems
    assert any("gone-data.json" in p for p in problems), problems
    assert any("gone-icon.png" in p for p in problems), problems
