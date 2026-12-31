"""fix33 守卫：inline script 本地加载/meta 分享图/JSON-LD/SMIL 悬空。"""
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
GOOD_FILES = {"worker.js": b"x", "sw.js": b"x", "mod.js": b"x",
              "share.png": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        '<meta property="og:image" content="share.png">'
        '<meta name="twitter:image" content="https://cdn.example/x.png">'
        '<script>navigator.serviceWorker.register("/ui2/sw.js");'
        'navigator.serviceWorker.register("/v1/push/sw.js");'
        'new Worker("./worker.js");'
        'audioWorklet.addModule("worker.js");'
        'import("./mod.js"); import("react");'
        'import(`./mod.js`); import(`./${name}.js`);'
        'const u = new URL("./worker.js", import.meta.url);'
        'fetch("./api/items");</script>'
        '<script type="application/ld+json">'
        '{"image":"share.png","logo":{"url":"icons/icon-192.png"}}'
        '</script>'
        '<svg><image href="share.png">'
        '<animate attributeName="href" values="share.png;share.png"/>'
        '</image></svg>')
    ui2 = _tree(tmp_path, html, GOOD_FILES)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        '<script>new Worker("./gone-worker.js")</script>',
        '<script>new SharedWorker("gone.js")</script>',
        '<script>new window.Worker("./gone.js")</script>',
        '<script>navigator.serviceWorker.register("./gone-sw.js")'
        '</script>',
        '<script>navigator.serviceWorker.register("/ui2/gone-sw.js")'
        '</script>',
        '<script>navigator.serviceWorker["register"]("./gone.js")'
        '</script>',
        '<script>CSS.paintWorklet.addModule("./gone.js")</script>',
        '<script>import("./gone.js")</script>',
        '<script type="module">import(`./gone.js`)</script>',
        '<script>const u=new URL("./gone.js",import.meta.url)</script>',
        '<meta property="og:image" content="./gone.png">',
        '<meta name="twitter:image" content="./gone.png">',
        '<meta name="msapplication-TileImage" content="./gone.png">',
        '<meta name="msapplication-square150x150logo" '
        'content="./gone.png">',
        '<script type="application/ld+json">'
        '{"image":"./gone.png"}</script>',
        '<script type="application/ld+json">'
        '{"logo":[{"contentUrl":"./gone.png"}]}</script>',
        '<svg><animate attributeName="href" values="./gone.png"/>'
        '</svg>',
        '<svg><set attributeName="xlink:href" to="./gone.svg"/></svg>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / f"f{i}", BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert any("gone" in p for p in problems), (form, problems)
    # 源树 ui2-clean 的 /ui2/ 绝对引用对运行时树判定：
    # sw.js 只在运行时树生成，不误报；运行时树也缺则真红。
    clean = _tree(tmp_path / "clean",
                  BASE + '<script>navigator.serviceWorker'
                  '.register("/ui2/sw.js")</script>', GOOD_FILES)
    clean = clean.rename(tmp_path / "clean" / "ui2-clean")
    runtime = tmp_path / "clean" / "ui2-workbench"
    runtime.mkdir()
    (runtime / "sw.js").write_bytes(b"x")
    assert guard.check_ui2(clean) == []
    (runtime / "sw.js").unlink()
    assert any("sw.js" in p for p in guard.check_ui2(clean))
    # JSON-LD 坏 JSON 真红
    ui2 = _tree(tmp_path / "badld",
                BASE + '<script type="application/ld+json">{oops'
                '</script>', GOOD_FILES)
    assert any("JSON-LD" in p for p in guard.check_ui2(ui2))
