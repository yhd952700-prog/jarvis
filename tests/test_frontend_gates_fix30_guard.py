"""fix30 守卫：前端护栏 manifest/本地资产/双生树不悬空。"""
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


def _tree(base: Path, html: str, manifest=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    if manifest is not None:
        (ui2 / "manifest.webmanifest").write_text(
            manifest if isinstance(manifest, str)
            else json.dumps(manifest), encoding="utf-8")
    return ui2


GOOD_MANIFEST = {
    "start_url": "/ui2/", "scope": "/ui2/",
    "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}],
}
GOOD_HTML = ('<link rel="manifest" href="manifest.webmanifest">'
             '<link rel="icon" href="icons/icon-192.png">'
             '<a href="#view-chat">x</a><a href="https://example.com">y</a>')


def test_good_tree_passes(tmp_path):
    guard = _load()
    assert guard.check_ui2(_tree(tmp_path, GOOD_HTML, GOOD_MANIFEST)) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    # manifest 缺席
    ui2 = _tree(tmp_path / "a", "<html></html>", GOOD_MANIFEST)
    assert any("无 manifest" in p for p in guard.check_ui2(ui2))
    # 单引号/无引号 manifest 悬空 + 本地资产悬空
    ui2 = _tree(tmp_path / "b",
                "<link href='gone.webmanifest'>"
                "<img src=assets/gone.js>")
    problems = guard.check_ui2(ui2)
    assert any("gone.webmanifest" in p for p in problems)
    assert any("assets/gone.js" in p for p in problems)
    # manifest 图标悬空 + 坏 JSON
    bad = dict(GOOD_MANIFEST, icons=[{"src": "icons/gone.png"}])
    ui2 = _tree(tmp_path / "c", GOOD_HTML, bad)
    assert any("icon 悬空" in p for p in guard.check_ui2(ui2))
    ui2 = _tree(tmp_path / "d", GOOD_HTML, "{not json")
    assert any("合法 JSON" in p for p in guard.check_ui2(ui2))
    # 路径穿越出树
    ui2 = _tree(tmp_path / "e",
                '<link href="manifest.webmanifest">'
                '<img src="../secret.png">', GOOD_MANIFEST)
    assert any("secret.png" in p for p in guard.check_ui2(ui2))


def test_main_checks_both_twin_trees():
    src = (ROOT / "scripts" / "check_frontend_guardrails.py").read_text(
        encoding="utf-8")
    assert "check_ui2(UI2_WORKBENCH) + check_ui2(UI2_CLEAN)" in src
