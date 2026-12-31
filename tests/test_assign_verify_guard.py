"""派任务复验守卫：登记与复验测配套在位（2026-12-26）。"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_assign_fix_doc_and_verify_tests_present():
    doc = os.path.join(ROOT, "docs/ASSIGN-FIX-20261226.md")
    text = open(doc, encoding="utf-8").read()
    assert "Independent re-verify" in text
    assert "bogus" in text and "fail" in text
    for name in ("test_assign_workbench_bot_20261226.py",
                 "test_assign_verify_20261226.py"):
        path = os.path.join(ROOT, "tests/gateway", name)
        assert os.path.exists(path), name
