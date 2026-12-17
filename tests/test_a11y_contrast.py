"""E13 (Wave 3): WCAG contrast gate as pytest.

Runs the same check as ``scripts/a11y_contrast.py``: every declared text
pair in tokens.css + both theme overlays must meet WCAG 2.1 AA
(4.5:1 normal text, 3:1 focus indicator). Fails with the failing pairs.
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
    assert len(report["pairs"]) >= 20
