"""Separation residual: verdict/facts consistency, bounded patterns."""
from pathlib import Path

from src.common.audit_value import (
    separation_facts_or_none as facts,
    separation_verdict_or_none as verdict,
)
from src.upgrade.separation import _judged_path, _judged_patterns


def _v(layout, checks, ok=None):
    if ok is None:
        ok = all(c["ok"] for c in checks)
    return verdict({"ok": ok, "layout": layout, "checks": checks},
                   [c["name"] for c in checks])


def test_verdict_code_ok_layout_consistent():
    assert _v("separated", [{"name": "data_dir", "ok": True,
                             "code": "same"}]) is None
    assert _v("invalid", [{"name": "data_dir", "ok": True,
                           "code": "outside"}]) is None
    assert _v("portable", [{"name": "data_dir", "ok": True,
                            "code": "outside"}]) is None
    assert _v("separated", [{"name": "data_dir", "ok": True,
                             "code": "portable_protected"}]) is None
    assert _v("separated", [
        {"name": "data_dir", "ok": True, "code": "outside"},
        {"name": "state_dir", "ok": True, "code": "same"}]) is None
    assert _v("separated", [
        {"name": "data_dir", "ok": True, "code": "inside_protected"}]
    ) is None
    # Legit verdicts stay.
    assert _v("separated", [{"name": "data_dir", "ok": True,
                             "code": "outside"}])["ok"] is True
    assert _v("portable", [{"name": "data_dir", "ok": True,
                            "code": "portable_protected"}])["ok"] is True
    assert _v("invalid", [{"name": "data_dir", "ok": False,
                           "code": "same"}])["ok"] is False
    assert _v("separated", [
        {"name": "data_dir", "ok": True, "code": "outside"},
        {"name": "backup_root", "ok": False,
         "code": "inside_unprotected"}])["ok"] is False


def test_verdict_expected_names_exact():
    good = {"ok": True, "layout": "separated",
            "checks": [{"name": "data_dir", "ok": True,
                        "code": "outside"}]}
    assert verdict(good, ["data_dir", "data_dir"]) is None
    assert verdict(good, ["state_dir"]) is None
    assert verdict(good, "data_dir") is None
    assert verdict(good, [b"data_dir"]) is None
    assert verdict(good, ["data_dir"]) is not None


def test_facts_consistent():
    assert facts({"state_present": False,
                  "state_within_app": True}) is None
    assert facts({"backup_present": False,
                  "backup_protected": True}) is None
    assert facts({"data_eq_app": True,
                  "data_within_app": False}) is None
    assert facts({"data_eq_app": True,
                  "app_within_data": False}) is None
    assert facts({"app_within_data": True,
                  "data_within_app": True,
                  "data_eq_app": False}) is None
    assert facts({"data_within_app": False,
                  "data_protected": True}) is None
    assert facts({"data_eq_app": True, "app_within_data": True,
                  "data_within_app": True}) is not None
    assert facts({"state_present": False, "state_within_app": False,
                  "state_protected": False}) is not None
    assert facts({}) == {}


def test_patterns_bounded_and_relative():
    assert _judged_patterns(["data/**"] * 100000) is None
    assert _judged_patterns(["/etc/**"]) is None
    assert _judged_patterns(["../**"]) is None
    assert _judged_patterns(["data/../../etc"]) is None
    assert _judged_patterns(["sk-" + "a" * 24]) is None
    assert _judged_patterns(["data/**", "data/**"]) == ("data/**",)
    assert _judged_patterns("data/**") == ("data/**",)
    assert _judged_patterns(["data", "*.pem"]) == ("data", "*.pem")
    assert _judged_patterns(None) == ()


def test_judged_path_evil_and_alias():
    class EvilPath(Path):
        def __str__(self):
            raise RuntimeError("hook")
    assert _judged_path(EvilPath("/tmp/app")) is None
    assert _judged_path("/tmp/app/data:ads") is None
    assert _judged_path("/tmp/app/CON") is None
    assert _judged_path("/tmp/app/data.") is None
    assert _judged_path("/tmp/app/data") is not None
