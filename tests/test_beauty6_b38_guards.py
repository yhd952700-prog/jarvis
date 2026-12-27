"""Beauty6 b38: per-page audit batch 13 (work / org / calendar
re-audit), design-spec horizontal compare, shape unchanged.

Measured before (desktop+mobile true-click menu -> work/org/
calendar): h2 fs-24/20, chips 44/fs-13, keys 44 aligned,
overflow0 pageerror0. Asymmetries: (1) desktop left head search
button x134 w44 and collapse button x159 w44 overlap by 19px --
b36 raised the four left keys to ctl 44 but the head row total
(space-sel fixed 110 + 3x44 + gaps + padding) exceeds the side
width, so the search span shrinks under its fixed button;
(2) org 3D office pill sits at page left x304 (mobile x17) while
the org column is centred (x597 w518) -- b24 residual;
(3) empty-state container inherits fs-16 on work/calendar vs
card body fs-14 tier (b37 app-card) and its own title fs-15.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b38_audit_batch_recorded():
    for marker in ("b38", "工作", "组织", "日历"):
        assert marker in CHECKLIST, marker


def test_b38_left_head_keys_do_not_overlap():
    assert ".side-head #jcSearchBtn{flex:none}" in INDEX
    assert ".side-head .space-sel{flex:1 1 auto;min-width:0;width:auto}" in INDEX


def test_b38_org_3d_pill_centred_and_empty_state_tier():
    assert "#jcLiving3DBtn{display:block;margin-left:auto;margin-right:auto}" in INDEX
    assert "margin:var(--sp-4) auto" in INDEX
    assert ".empty-state{font-size:var(--fs-14)}" in INDEX
