"""E12 (Wave 3): i18n coverage gate as pytest.

Runs the same check as ``scripts/i18n_coverage.py``: ui2 (sole frontend
authority) must be present and its English dictionary must cover every
CJK literal on the host readable surface + frontend/src (static entries,
parameterized entries for dynamic templates, no CJK left in values);
the legacy console surface was deleted 2026-12-24 and its
present-only branch retired 2026-12-25. Fails with the missing
list so the fix is obvious.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "i18n_coverage.py"


def _load():
    spec = importlib.util.spec_from_file_location("i18n_coverage", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["i18n_coverage"] = module
    spec.loader.exec_module(module)
    return module


def test_i18n_coverage_core_pages_zero_missing():
    cov = _load()
    report = cov.check()
    assert report["surfaces"]["ui2"] is True
    assert report["ui2_cjk_literals"] > 0
    # ui2 English guard (global29 shard D): zero residual on the
    # host readable surface + frontend/src against locales/en.json.
    assert report["ui2_missing_static"] == [], (
        "ui2 static CJK without EN entry: "
        + str(report["ui2_missing_static"][:20]))
    assert report["ui2_missing_dynamic"] == [], (
        "ui2 dynamic template without parameterized EN entry: "
        + str(report["ui2_missing_dynamic"][:20]))
    assert report["en_values_cjk"] == 0
    assert report["en_entries"] >= 4303
    assert report["ui2_pattern_entries"] >= 29
