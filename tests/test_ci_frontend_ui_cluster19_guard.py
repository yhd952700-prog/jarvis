"""cluster19: shipped non-JS assets + maskable icon must be budgeted.

measure_budget only sized ui2-clean/assets/*.js (top level) and the
192/512 icons: 2.53MB of shipped non-JS assets (living3d .glb world,
monaco .css/.ttf, world.json) and the 81KB maskable icon added in
cluster18 escaped the perf gate entirely -- they could grow without
limit while the gate stayed green. Every shipped asset file must be
measured (JS lazy chunks vs non-JS, recursively) and every shipped
icon must have a budget key.
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
NEW_KEYS = (
    "icon_512_maskable_max_bytes",
    "shipped_non_js_asset_max_raw_bytes",
    "shipped_non_js_assets_total_max_raw_bytes",
)


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_root(tmp_path):
    (tmp_path / "ui2-clean" / "icons").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "assets" / "nested").mkdir(parents=True)
    (tmp_path / "frontend" / "src" / "workbench").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "index.html").write_text(
        "/*__JARVIS_ISLANDS_START__*/x/*__JARVIS_ISLANDS_END__*/",
        encoding="utf-8")
    (tmp_path / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        "", encoding="utf-8")
    for name, size in (("icon-192.png", 10), ("icon-512.png", 20),
                       ("icon-512-maskable.png", 30)):
        (tmp_path / "ui2-clean" / "icons" / name).write_bytes(b"x" * size)
    (tmp_path / "ui2-clean" / "assets" / "chunk.js").write_bytes(b"x" * 100)
    (tmp_path / "ui2-clean" / "assets" / "nested" / "deep.js").write_bytes(
        b"x" * 50)
    (tmp_path / "ui2-clean" / "assets" / "world.glb").write_bytes(b"x" * 700)
    (tmp_path / "ui2-clean" / "assets" / "nested" / "font.ttf").write_bytes(
        b"x" * 300)
    # cluster20: measure_budget fail-closes on missing shipped
    # ui2-workbench sw.js/rig, synthetic root must carry them.
    (tmp_path / "ui2-workbench" / "rig").mkdir(parents=True)
    (tmp_path / "ui2-workbench" / "sw.js").write_bytes(b"x" * 40)
    (tmp_path / "ui2-workbench" / "rig" / "base.png").write_bytes(b"x" * 60)
    # cluster26/43: measure_budget fail-closes on missing PWA
    # manifests / workbench twin index; synthetic root carries them.
    (tmp_path / "ui2-clean" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    return tmp_path


def test_measure_counts_maskable_and_non_js_assets(tmp_path):
    mod = _module()
    measured = mod.measure_budget(_synthetic_root(tmp_path))
    assert measured["icon_512_maskable_max_bytes"] == 30
    assert measured["shipped_non_js_asset_max_raw_bytes"] == 700
    assert measured["shipped_non_js_assets_total_max_raw_bytes"] == 1000
    # Nested JS is a lazy chunk too, not invisible to the gate.
    assert measured["lazy_chunks_total_max_raw_bytes"] == 150
    assert measured["lazy_chunk_max_raw_bytes"] == 100


def test_shipped_budget_covers_new_keys_not_inflated():
    mod = _module()
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    measured = mod.measure_budget(ROOT)
    for key in NEW_KEYS:
        assert key in budget, key
        assert measured[key] <= budget[key] <= measured[key] * 1.10, (
            key, measured[key], budget[key])


def test_tightened_non_js_budget_fails_closed(tmp_path):
    mod = _module()
    root = _synthetic_root(tmp_path)
    measured = mod.measure_budget(root)
    assert "shipped_non_js_assets_total_max_raw_bytes" in measured
    budget = {k: 10 ** 9 for k in measured if not k.startswith("_")}
    budget["shipped_non_js_assets_total_max_raw_bytes"] = 1
    failures = mod.check_budget(root, budget)
    assert any("shipped_non_js_assets_total" in f for f in failures), failures
