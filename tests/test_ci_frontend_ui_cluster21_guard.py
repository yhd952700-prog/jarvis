"""cluster21: external refs / @font-face must scan shipped assets.

measure_budget counted external script/style/font refs and
@font-face in index.html only. The shipped lazy assets (~15MB of
JS/CSS) were never scanned: an island could load a CDN
script/style/font while every external budget read 0 against a 0
budget, and 7 local @font-face faces already ship in
monaco/calendar/rich-text chunks outside any count. External
counts now cover index + shipped text assets + sw.js, and shipped
asset @font-face faces get their own exact-locked budget key.
data:font stays excluded from the asset scan: file-preview builds
that URI at runtime from the user's own file.
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_root(tmp_path):
    (tmp_path / "ui2-clean" / "icons").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "assets").mkdir(parents=True)
    (tmp_path / "frontend" / "src" / "workbench").mkdir(parents=True)
    (tmp_path / "ui2-workbench" / "rig").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "index.html").write_text(
        "/*__JARVIS_ISLANDS_START__*/x/*__JARVIS_ISLANDS_END__*/",
        encoding="utf-8")
    (tmp_path / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        "", encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (tmp_path / "ui2-clean" / "icons" / name).write_bytes(b"x" * 10)
    (tmp_path / "ui2-clean" / "assets" / "chunk.js").write_text(
        "@font-face{font-family:a;src:url(./a.ttf)}"
        "@font-face{font-family:b;src:url(./b.ttf)}"
        "const s='<script src=\"https://cdn.example/x.js\">';"
        "const f='url(//cdn.example/f.woff2)';"
        "const d='data:font/opentype;base64,AAAA';",
        encoding="utf-8")
    (tmp_path / "ui2-clean" / "assets" / "style.css").write_text(
        "@import 'https://cdn.example/x.css';", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "sw.js").write_bytes(b"x" * 40)
    (tmp_path / "ui2-workbench" / "rig" / "base.png").write_bytes(b"x" * 50)
    # cluster26/43: measure_budget fail-closes on missing PWA
    # manifests / workbench twin index; synthetic root carries them.
    (tmp_path / "ui2-clean" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    return tmp_path


def test_measure_scans_shipped_assets_for_external_and_font_face(tmp_path):
    measured = _module().measure_budget(_synthetic_root(tmp_path))
    assert measured["shipped_asset_font_face_max_count"] == 2
    assert measured["external_script_or_style_refs_max"] == 2
    assert measured["external_font_refs_max"] == 1


def test_shipped_budget_exact_locks_asset_font_faces():
    mod = _module()
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    measured = mod.measure_budget(ROOT)
    key = "shipped_asset_font_face_max_count"
    assert budget[key] == measured[key] > 0, (key, measured[key], budget[key])
    assert measured["external_script_or_style_refs_max"] == 0
    assert measured["external_font_refs_max"] == 0


def test_tightened_asset_font_face_budget_fails_closed(tmp_path):
    mod = _module()
    root = _synthetic_root(tmp_path)
    measured = mod.measure_budget(root)
    budget = {k: 10 ** 9 for k in measured if not k.startswith("_")}
    budget["shipped_asset_font_face_max_count"] = 1
    budget["$comment"] = "cluster21 guard"
    failures = mod.check_budget(root, budget)
    assert any("shipped_asset_font_face" in f for f in failures), failures
