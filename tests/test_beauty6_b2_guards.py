"""Beauty round 6 batch 2 guards (all windows / all buttons,
horizontal comparison, shape unchanged).

Measured 2026-12-26 dual-end true-click audit (desktop 1280x900,
mobile 390x844; work tabs/calendar/connect/apps/settings/org/
create-second/popups), heights on 36/40/44/48/52 tiers except:
1. Search inputs two shapes: settings/apps search rd-12 while
   skills search (jc-sk-q) rd-pill; jc-apps-q source also pill
   (masked by .page search rule). Same role, one shape.
2. Connect actions pair: disc-btn pill fs-13 (declared fs-14
   eaten by #view-models .chip) beside connect primary rd-12
   fs-15, same 48px row, two shapes.
3. Page primary buttons no height tier: desktop h48, mobile
   h44, task dispatch h45 both ends (padding+line-height).
4. Routine create chip stretched h53 desktop / h45 mobile by
   .work-form flex stretch beside wrapping span; chips are 44.
5. Calendar fc buttons: declared rd-12/fs-13 eaten by
   FullCalendar injected CSS (rd-4/fs-16/pad 6.4x10.4).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_b6_search_inputs_one_shape():
    assert ".jc-sk-q{flex:1;min-width:220px;min-height:var(--ctl);" \
        "border:1px solid var(--line);border-radius:var(--rd-12);" in HOST
    assert ".jc-apps-q{flex:1;min-width:220px;min-height:var(--ctl);" \
        "border:1px solid var(--line);border-radius:var(--rd-12);" in HOST


def test_b6_connect_actions_pair_one_shape():
    assert "#view-models .jc-connect-actions .disc-btn," \
        "#phone .jc-connect-actions .disc-btn{" \
        "border-radius:var(--rd-12);font-size:var(--fs-15)}" in HOST


def test_b6_page_primary_height_tier():
    assert ".page .btn-p,.ph-page .btn-p{width:auto;" \
        "height:var(--ctl-modal);min-height:var(--ctl-modal);" \
        "box-sizing:border-box;padding:0 var(--sp-5);margin-top:0}" in HOST


def test_b6_work_form_no_stretch_chip():
    assert ".work-form{display:flex;gap:var(--sp-2);flex-wrap:wrap;" \
        "align-items:center;margin-bottom:var(--sp-3)}" in HOST


def test_b6_calendar_button_shape():
    assert "body .jc-cal .fc .fc-button{border-radius:var(--rd-12);" \
        "font-size:var(--fs-13);padding:0 var(--sp-3)}" in HOST
