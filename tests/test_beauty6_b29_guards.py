"""Beauty6 b29: fifth page-audit batch (templates/knowledge/files).

Horizontal compare measured: work subpages h2 24px at x304 desktop /
20px mobile, tab chips fs-13/44px, knowledge buttons all 44px/fs-13
inputs 44px/fs-14, files empty primary 48px/fs-15 one per page,
templates advanced run keys 44px/fs-14; two asymmetries fixed:
mobile empty-state title rendered 20px (page-title size) because the
fs-15 empty-state heading rule listed #view-work/#view-space but not
#phone, while desktop empty title is fs-15; the 更多工具（高级） fold
summary rendered 44px/fs-13 because details.adv had no ctl-lg rule,
while every management fold (details.jc-adv) on the same work page and
settings adv-fold summaries are ctl-lg/fs-14. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b29_fifth_batch_audit_recorded():
    for marker in ("b29", "模板", "知识页", "文件页", "横比"):
        assert marker in CHECKLIST, marker


def test_b29_mobile_empty_title_aligns_fs15():
    assert ("#view-work .empty-state h2,#view-work .empty-state h3,"
            "#phone .empty-state h2,#phone .empty-state h3,"
            "#view-space .empty-state h2,#view-space .empty-state h3"
            "{font-size:var(--fs-15);font-weight:var(--fw-med)}") in INDEX


def test_b29_more_tools_fold_aligns_ctl_lg():
    assert ("#view-work details.adv>summary,#phone details.adv>summary"
            "{min-height:var(--ctl-lg);box-sizing:border-box;"
            "padding:var(--sp-2) var(--sp-4);font-size:var(--fs-14)}"
            ) in INDEX
