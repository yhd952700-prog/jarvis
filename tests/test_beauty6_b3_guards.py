"""Beauty round 6 batch 3 guards (all windows / all buttons,
horizontal comparison, shape unchanged).

Measured 2026-12-26 dual-end true-click audit (desktop 1280x900,
mobile 390x844; empty home/notify/create+advanced/chat/dispatch/
profile/search/settings folds/org), heights on 36/40/44/48/52
tiers except:
1. Dispatch modal primary 派出 h45 both ends (padding-derived
   .btn-p) while create/profile modal primaries are ctl-modal
   48 in .modal-foot. Same modal primary, one height.
2. Global-search dialog shell rd-16 on panel (cream) while
   every .modal is rd-24 on raised; its search input h52
   desktop while settings/apps/skills search inputs are ctl
   44 fs-15. Same dialog/search role, one shape.
3. Composer input fs-15 desktop but fs-14 mobile (#phone
   input rule eats .comp-in fs-15); shell padding sp-2
   desktop vs sp-1 mobile. Same input row, one shape.
4. Create advanced group summaries pad sp-1/spx-2 while the
   advanced summary and profile summaries pad sp-2/spx-2,
   all min-height ctl. Same fold row, one padding.
5. Notification panel header button h40 desktop (sp-10)
   while menu-pop items and modal close are ctl 44 and the
   same button is 44 on mobile.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_b6_modal_primary_height_tier():
    assert ".modal .btn-p{height:var(--ctl-modal);" \
        "min-height:var(--ctl-modal);box-sizing:border-box;" \
        "padding-top:0;padding-bottom:0}" in HOST


def test_b6_search_dialog_shell_and_input():
    assert ".jc-gs-box{width:min(var(--win-lg),100%);" \
        "max-height:76vh;overflow:auto;background:var(--raised);" \
        "border-radius:var(--rd-24);box-shadow:var(--shadow-float);" \
        "padding:var(--sp-4)}" in HOST
    assert ".jc-gs-box input{width:100%;min-height:var(--ctl);" in HOST


def test_b6_composer_one_shape_both_ends():
    assert "#phone .comp-in input{font-size:var(--fs-15)}" in HOST
    assert ".phone .comp-in{gap:var(--sp-2);" \
        "padding:var(--sp-2) var(--sp-2) var(--sp-2) var(--sp-2)}" in HOST


def test_b6_adv_group_summary_padding():
    assert "details.adv summary{min-height:var(--ctl);" \
        "display:flex;align-items:center;cursor:pointer;" \
        "font-size:var(--fs-13);font-weight:var(--fw-med);" \
        "color:var(--ink2);padding:var(--sp-2) var(--spx-2);" \
        "list-style:none}" in HOST


def test_b6_notify_header_button_height():
    assert "body .jc-npanel .hd button{min-width:var(--ctl);" \
        "height:var(--ctl);min-height:var(--ctl);padding:0 var(--sp-2)" in HOST
    assert "body .jc-npanel .hd button{min-width:var(--sp-10)" not in HOST
