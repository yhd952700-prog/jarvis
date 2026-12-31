"""fix34 守卫：meta 分享媒体/msapplication-config/itemprop 与
inline script 本地导航/加载目标悬空。"""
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
    (ui2 / "manifest.webmanifest").write_text(json.dumps({
        "start_url": "/ui2/", "scope": "/ui2/",
        "icons": [{"src": "icons/icon-192.png"}]}), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"clip.mp4": b"x", "browserconfig.xml": b"x",
              "page.html": b"x", "pic.png": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        '<meta property="og:video" content="clip.mp4">'
        '<meta property="og:audio:url" '
        'content="https://cdn.example/a.mp3">'
        '<meta name="twitter:player" content="page.html">'
        '<meta name="msapplication-config" '
        'content="browserconfig.xml">'
        '<meta itemprop="image" content="pic.png">'
        '<script>location.href = "page.html";'
        'location.assign("/v1/home");'
        'window.open("https://example.com/");'
        'const i = new Image(); i.src = "pic.png";'
        'i.src = "data:image/png;base64,xx";'
        'el.setAttribute("src", "pic.png");'
        'document.write(\'<img src="pic.png">\');'
        'document.write(\'<script src="\');'
        'fetch("./api/items");</script>')
    ui2 = _tree(tmp_path, html, GOOD_FILES)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        '<meta property="og:video" content="gone.mp4">',
        '<meta property="og:video:secure_url" content="gone.mp4">',
        '<meta property="og:audio" content="gone.mp3">',
        '<meta name="twitter:player" content="gone.html">',
        '<meta name="twitter:player:stream" content="gone.mp4">',
        '<meta name="msapplication-config" content="gone.xml">',
        '<meta itemprop="image" content="gone.png">',
        '<meta itemprop="contentUrl" content="gone.mp4">',
        '<script>location.href = "gone.html"</script>',
        '<script>location = "gone.html"</script>',
        '<script>location.assign("gone.html")</script>',
        '<script>location.replace(`gone.html`)</script>',
        '<script>window.open("gone.html")</script>',
        '<script>open("gone.html")</script>',
        '<script>const i=new Image(); i.src="gone.png"</script>',
        '<script>a.href = "gone.html"</script>',
        '<script>el.setAttribute("src", "gone.png")</script>',
        "<script>el.setAttribute('href', 'gone.html')</script>",
        '<script>document.write(\'<img src="gone.png">\')</script>',
        '<script>document.writeln("<a href=\\"gone.html\\">x</a>")'
        '</script>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert any("gone" in p for p in problems), (form, problems)
