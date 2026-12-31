"""Beauty6 b36: per-page audit batch 11 (left space/search/collapse,
create Bot advanced), design-spec horizontal compare, shape unchanged.

Measured before (desktop+mobile true-click space menu, search,
collapse/expand, create first employee + expand all advanced):
space menu items 44px, search input 44px/fs-15, create inputs/selects
44px/fs-14, close 44px aligned. Asymmetries: desktop side-head four
keys (space/search/collapse/create) 40x40 while mobile ph-head keys
44x44 ctl tier (b33 fixed mobile only); space menu item text inherits
fs-16 vs menu fs-14; avatar option labels fs-11 below fs-12 floor;
create advanced summary 48px desktop (mobile wraps 76px) vs adv
ctl-lg 52px tier (b29) and group summaries 44px.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b36_audit_batch_recorded():
    for marker in ("b36", "全部空间", "收起", "创建"):
        assert marker in CHECKLIST, marker


def test_b36_desktop_side_head_keys_ctl_tier():
    assert (".side-head .space-sel,.side-head .jc-search-btn,"
            ".side-head #rosterCollapseBtn,.side-head .iconbtn,"
            ".side-head .create-plus{height:var(--ctl);"
            "min-height:var(--ctl)}") in INDEX
    assert (".side-head .jc-search-btn,.side-head .iconbtn,"
            ".side-head .create-plus{min-width:var(--ctl)}") in INDEX
    assert ".jc-space-menu .jc-space-item{font-size:var(--fs-14)}" in INDEX


def test_b36_create_avatar_label_floor_and_adv_summary():
    assert (".jc-create .avopt span{font-size:var(--fs-12);"
            "height:calc(var(--fs-12)*1.2*2 + var(--sp-1)*2)}") in INDEX
    assert (".jc-create .adv>summary{min-height:var(--ctl-lg);"
            "line-height:var(--lh-tight)}") in INDEX
