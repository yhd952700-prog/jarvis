"""E12 (Wave 3): i18n coverage gate as pytest.

Runs the same check as ``scripts/i18n_coverage.py``: ui2 (sole frontend
authority) must be present and its CJK literal inventory is reported as
the not-yet-covered English baseline; the legacy console surface is
present-only -- when in place, every CJK literal on its 13 core pages
must have an EN entry in DICT/FRAGMENTS, every dynamic template must
have a verified PATTERNS regex, and no dynamic template may be
unlisted. Fails with the missing list so the fix is obvious.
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
    assert report["missing_static"] == {}, (
        "static CJK without EN entry: "
        + str(report["missing_static"])
    )
    assert report["missing_dynamic"] == {}, (
        "dynamic template without PATTERNS/EXCLUDED: "
        + str(report["missing_dynamic"])
    )
    assert report["unverified_dynamic"] == [], (
        "dynamic template whose PATTERNS regex is not in jarvis-i18n.js: "
        + str(report["unverified_dynamic"])
    )
    assert report["surfaces"]["ui2"] is True
    assert report["ui2_cjk_literals"] > 0
    # Legacy present-only: in place -> all 13 core files checked;
    # wholly absent (retirement step 8 state) -> skipped, not a crash.
    assert len(report["checked_files"]) == (
        13 if report["surfaces"]["legacy"] else 0)
