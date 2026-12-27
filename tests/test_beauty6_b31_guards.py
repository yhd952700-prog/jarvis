"""Beauty6 b31: per-page audit batch 6 (notifications / audit /
employee profile), design-spec horizontal compare, shape unchanged.

Measured before: desktop notify panel 224px wide vs mobile 320px
(long foot lines wrap mid-phrase, empty-state small wraps 2 lines);
notify item action buttons min-height ctl-sm 36px (later
.jc-npanel button rule) vs close/approval buttons ctl 44px, item
kind label fs-12 vs chip fs-13 elsewhere; employee-profile
advanced fold summary min-height ctl 44px vs other adv folds
ctl-lg 52px/fs-14 (b29), profile avatar 92px vs mascot tier 96px.
Audit section measured aligned (h2 24px x304, card 760px, buttons
44px/fs-14, log empty title fs-15/body fs-13) - no change.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b31_audit_batch_recorded():
    for marker in ("b31", "通知", "审计", "员工资料"):
        assert marker in CHECKLIST, marker


def test_b31_notify_panel_width_and_item_keys_unified():
    assert "body:not(.mobile) .jc-npanel{width:min(320px,calc(100vw - 28px))}" in INDEX
    assert ".jc-npanel .jc-nitem .acts button{min-height:var(--ctl)}" in INDEX
    assert ".jc-nitem .kind{font-size:var(--fs-13)}" in INDEX


def test_b31_profile_adv_fold_and_avatar_unified():
    assert (".jc-profile-edit details.adv>summary{min-height:var(--ctl-lg);"
            "font-size:var(--fs-14)}") in INDEX
    assert ".jc-profile-av{width:calc(var(--ctl)*2 + var(--sp-2));height:calc(var(--ctl)*2 + var(--sp-2))}" in INDEX
    assert ".jc-profile-av img{width:calc(var(--ctl)*2 + var(--sp-2));height:calc(var(--ctl)*2 + var(--sp-2))}" in INDEX
