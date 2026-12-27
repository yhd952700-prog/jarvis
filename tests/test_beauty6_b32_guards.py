"""Beauty6 b32: per-page audit batch 7 (message bubbles / composer /
modal), design-spec horizontal compare, shape unchanged.

Measured before (modal true-click create-first-employee; bubbles and
composer do not render without an employee, so real-class fixture
measured CSS tiers, labelled as such): modal desktop 560px/mobile
358px, h3 fs-20, label fs-12, input 44px/fs-14, cancel/confirm equal
260x48 fs-15, close 44px - aligned, no change. Bubble fs-15,
composer comp-in 62px, input 44px/fs-15, attach/send 44px, dispatch
chip 44px/fs-13 - aligned.
Asymmetries: desktop msg-reacts buttons 19px tall, quick buttons
37px, queue action buttons 27px/fs-12 (mobile all 44px via global
rule); skill-chips and mention buttons inherit fs-16 vs chip fs-13 /
menu fs-14 tiers.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b32_audit_batch_recorded():
    for marker in ("b32", "消息气泡", "输入框", "弹窗"):
        assert marker in CHECKLIST, marker


def test_b32_small_pill_keys_unified_ctl():
    assert "body .msg-reacts button{min-height:var(--ctl)}" in INDEX
    assert "body .quick button{min-height:var(--ctl)}" in INDEX
    assert ("body .jc-queue-acts button,body .jc-queue-foot button"
            "{min-height:var(--ctl);font-size:var(--fs-13)}") in INDEX


def test_b32_chip_and_mention_font_tiers():
    assert "body .skill-chips button{font-size:var(--fs-13)}" in INDEX
    assert "body .jc-mention button{font-size:var(--fs-14)}" in INDEX
