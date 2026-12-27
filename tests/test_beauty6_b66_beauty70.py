"""beauty6-b66 guards: Hughes-approved 70-item beautify checklist registry.

70 items registered, numbered 01-70, shape/layout unchanged rule and
compare-before-sitewide rule recorded; button + first echelon marked
comparison-pending, nothing claimed sitewide before Hughes nods.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/BEAUTY-70-CHECKLIST-20261227.md"


def test_checklist_has_70_numbered_items():
    text = DOC.read_text(encoding="utf-8")
    nums = [int(n) for n in re.findall(r"^- \[[ x~]\] (\d\d) ", text, re.M)]
    assert nums == list(range(1, 71))


def test_rules_and_pending_state_recorded():
    text = DOC.read_text(encoding="utf-8")
    assert "位置、布局、形状一个不动" in text
    assert "点头" in text and "不偷偷换定版" in text
    # button + first echelon comparison pending, none sitewide-done yet
    assert text.count("- [~]") == 6
    assert "- [x]" not in text
