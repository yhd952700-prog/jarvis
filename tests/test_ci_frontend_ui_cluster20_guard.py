"""cluster20: ui2-workbench-only shipped payload must be budgeted.

measure_budget only sized ui2-clean (index/assets/icons): the
ui2-workbench-only shipped payload -- sw.js plus rig/** mascot rig
assets, 3.61MB across 93 files, shipped with the package per
test_packaging_ui2_workbench -- had no budget key at all and could
grow without limit while the perf gate stayed green. Every shipped
tree must be measured; missing/empty sw.js/rig fails closed.
"""
import importlib.util
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NEW_KEYS = (
    "workbench_sw_max_bytes",
    "workbench_rig_asset_max_raw_bytes",
    "workbench_rig_assets_total_max_raw_bytes",
)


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
    (tmp_path / "ui2-workbench" / "rig" / "rig-00").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "index.html").write_text(
        "/*__JARVIS_ISLANDS_START__*/x/*__JARVIS_ISLANDS_END__*/",
        encoding="utf-8")
    (tmp_path / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        "", encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (tmp_path / "ui2-clean" / "icons" / name).write_bytes(b"x" * 10)
    (tmp_path / "ui2-clean" / "assets" / "chunk.js").write_bytes(b"x" * 100)
    (tmp_path / "ui2-workbench" / "sw.js").write_bytes(b"x" * 40)
    (tmp_path / "ui2-workbench" / "rig" / "rig-engine.js").write_bytes(
        b"x" * 50)
    (tmp_path / "ui2-workbench" / "rig" / "rig-00" / "base.png").write_bytes(
        b"x" * 900)
    # cluster26/43: measure_budget fail-closes on missing PWA
    # manifests / workbench twin index; synthetic root carries them.
    (tmp_path / "ui2-clean" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    return tmp_path


def test_measure_counts_sw_and_rig_recursively(tmp_path):
    mod = _module()
    measured = mod.measure_budget(_synthetic_root(tmp_path))
    assert measured["workbench_sw_max_bytes"] == 40
    assert measured["workbench_rig_asset_max_raw_bytes"] == 900
    assert measured["workbench_rig_assets_total_max_raw_bytes"] == 950


def test_missing_sw_or_rig_fails_closed(tmp_path):
    mod = _module()
    root = _synthetic_root(tmp_path)
    (root / "ui2-workbench" / "sw.js").unlink()
    with pytest.raises(ValueError):
        mod.measure_budget(root)


def test_shipped_budget_covers_new_keys_not_inflated():
    mod = _module()
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    measured = mod.measure_budget(ROOT)
    for key in NEW_KEYS:
        assert key in budget, key
        assert measured[key] <= budget[key] <= measured[key] * 1.10, (
            key, measured[key], budget[key])


def test_tightened_rig_budget_fails_closed(tmp_path):
    mod = _module()
    root = _synthetic_root(tmp_path)
    measured = mod.measure_budget(root)
    budget = {k: 10 ** 9 for k in measured if not k.startswith("_")}
    budget["workbench_rig_assets_total_max_raw_bytes"] = 1
    failures = mod.check_budget(root, budget)
    assert any("workbench_rig_assets_total" in f for f in failures), failures
