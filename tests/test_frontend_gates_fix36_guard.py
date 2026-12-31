"""fix36 守卫：attributionsrc、applet object、object classid、
embed pluginspage/pluginurl、param source/object、msapplication-
badge/starturl、JSON-LD downloadUrl/installUrl、AMD require/define
与 System.import、ping/archive/classid 等引用属性 JS 赋值本地悬空。"""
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


def _tree(base: Path, html: str, files=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    manifest = {"start_url": "/ui2/", "scope": "/ui2/",
                "icons": [{"src": "icons/icon-192.png"}]}
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"page.html": b"x", "pic.png": b"x", "a.jar": b"x",
              "mod.js": b"x", "app.xap": b"x", "badge.xml": b"x",
              "app.dmg": b"x", "state.ser": b"x", "ctrl.ocx": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        '<img src="pic.png" attributionsrc="page.html">'
        '<applet object="state.ser"></applet>'
        '<object classid="clsid:1234"></object>'
        '<object classid="ctrl.ocx"></object>'
        '<embed src="pic.png" pluginspage="page.html" '
        'pluginurl="page.html">'
        '<object><param name="source" value="app.xap"></object>'
        '<meta name="msapplication-badge" '
        'content="frequency=30;polling-uri=badge.xml">'
        '<meta name="msapplication-starturl" content="page.html">'
        '<script type="application/ld+json">'
        '{"@type":"SoftwareApplication","downloadUrl":"app.dmg",'
        '"installUrl":"page.html"}</script>'
        "<script>require(['./mod.js','jquery'], function(){});"
        "define('named', ['./mod.js'], function(){});"
        "System.import('./mod.js');"
        "a.ping = 'page.html https://example.com/ping';"
        "img.attributionsrc = 'page.html';"
        "el.archive = 'a.jar';"
        'fetch("./api/items");</script>')
    ui2 = _tree(tmp_path, html, GOOD_FILES)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        '<img src="pic.png" attributionsrc="gone-attr">',
        '<applet object="gone.ser"></applet>',
        '<object classid="gone.ocx"></object>',
        '<embed src="pic.png" pluginspage="gone.html">',
        '<embed src="pic.png" pluginurl="gone.xpi">',
        '<object><param name="source" value="gone.xap"></object>',
        '<object><param name="object" value="gone.ser"></object>',
        '<meta name="msapplication-badge" '
        'content="frequency=30;polling-uri=gone.xml">',
        '<meta name="msapplication-starturl" content="gone.html">',
        '<script type="application/ld+json">'
        '{"@type":"SoftwareApplication",'
        '"downloadUrl":"gone.dmg"}</script>',
        '<script type="application/ld+json">'
        '{"@type":"SoftwareApplication",'
        '"installUrl":"gone-install"}</script>',
        "<script>require(['gone.js'], function(){})</script>",
        "<script>define(['gone.js'], function(){})</script>",
        "<script>define('named', ['gone.js'], function(){})</script>",
        "<script>System.import('gone.js')</script>",
        "<script>a.ping='gone-ping'</script>",
        "<script>img.attributionsrc='gone-attr'</script>",
        "<script>el.archive='gone.jar'</script>",
        "<script>el.classid='gone.ocx'</script>",
        "<script>el.setAttribute('attributionsrc','gone-attr')</script>",
        '<button onclick="require([\'gone.js\'])">x</button>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert any("gone" in p for p in problems), (form, problems)
