"""E13 (Wave 3): WCAG contrast gate as pytest.

Runs the same check as ``scripts/a11y_contrast.py``: ui2 (sole frontend
authority) declared text pairs must meet WCAG 2.1 AA (4.5:1 normal text,
3:1 focus indicator) fail-closed; legacy console palettes were
deleted 2026-12-24 and their present-only branch retired
2026-12-25. Fails with the failing pairs.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "a11y_contrast.py"


def _load():
    spec = importlib.util.spec_from_file_location("a11y_contrast", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["a11y_contrast"] = module
    spec.loader.exec_module(module)
    return module


def test_a11y_contrast_all_pairs_pass():
    cov = _load()
    report = cov.check()
    assert report["failures"] == [], (
        "contrast pairs below WCAG AA: " + str(report["failures"])
    )
    assert report["surfaces"]["ui2"] is True
    ui2_pairs = [r for r in report["pairs"] if r["label"].startswith("ui2 ")]
    assert len(ui2_pairs) >= 19
