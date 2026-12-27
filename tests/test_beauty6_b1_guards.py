"""Beauty round 6 batch 1 guards (all windows / all buttons,
horizontal comparison, shape unchanged).

Measured 2026-12-26 dual-end true-click audit (desktop 1280x900,
mobile 390x844; home/create/chat/menu/apps/settings):
1. Settings control slot (320px column) carried two shapes:
   set-btn/set-sel rd-12 fs-14 raised vs chip rd-pill fs-13 panel
   stretched to the same 320px. Same slot, one shape.
2. jc-connect-local was the only fs-11 button (every other
   ctl-sm text control is fs-12); badge parent font leaked in.
3. Mobile roster primary create measured h45 (44+border) while
   desktop empty-create primary is ctl-lg 52 and its own rule
   declares ctl-lg; box-sizing/override ate the tier.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_b6_settings_chip_matches_set_btn_shape():
    assert ".set-wrap .set-ctl .chip{border-radius:var(--rd-12);" \
        "font-size:var(--fs-14);background:var(--raised)}" in HOST


def test_b6_connect_local_font_tier():
    rule = HOST.split(".jc-connect-local{")[1][:260]
    assert "font-size:var(--fs-12)" in rule
    assert "min-height:var(--ctl-sm)" in rule


def test_b6_mobile_roster_primary_ctl_lg():
    assert "body.mobile .roster-empty-note .roster-empty-create{" \
        "height:var(--ctl-lg);min-height:var(--ctl-lg);" \
        "box-sizing:border-box}" in HOST
