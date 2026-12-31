"""Beauty round 2 batch 5 guards (rows 71-95, 2026-12-25).

Skill/tool enable confirms, tool detail, approval card/panel, bot
card, file entry, calendar event, reminder/routine, task detail,
notice/error toasts, message surfaces, avatar editor, shortcuts,
staged result, notify/dispatch/session/chat/room/comp panels, 3D
living, global search, split/print, files panel/preview; shape and
function unchanged, only inconsistencies measured in before shots
converged: notify toast/center keys 32px fs16 rd8 -> ctl44 pill
fs13, close x 21x19 square -> 44 pill + hover; message hover keys
31x27 asymmetric -> ctl-sm36 square (mobile already ctl44);
session/room search input browser-default 13.33px -> fs14;
chat/comp/chat-panel/approval/split chips fs12 -> fs13 (batch3/4
spec extended); calendar group keys 4px corners -> rd12 ends,
disabled today opacity 1 -> .55 (batch4 rule was overridden by
.fc specificity); org zoom keys square -> rd12; side menu / phone
back 44 square -> rd12 + hover. No new tokens, no new copy.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"


# ci45: batch comment markers were stripped by the ci43 gzip comment
# trim; guards anchor to each block's first CSS rule instead (same
# ordering/block semantics, no visual change).
def _css():
    s = INDEX.read_text(encoding="utf-8")
    return s[: s.index("</style>")]


def _block():
    css = _css()
    i = css.index(".nbtn{min-height:var(--ctl);")
    return css[i:css.index(".app{display:grid")]


def test_block_after_batch4_before_shell():
    css = _css()
    assert css.index("#view-apps .chip,#view-skills .chip") < css.index(".nbtn{min-height:var(--ctl);")
    assert css.index(".nbtn{min-height:var(--ctl);") < css.index(".app{display:grid")
    assert ".nbtn{min-height:var(--ctl);" in MIRROR.read_text(encoding="utf-8")
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_notify_keys_44():
    b = _block()
    assert (".nbtn{min-height:var(--ctl);border-radius:var(--rd-pill);"
            "padding:0 var(--sp-4);font-size:var(--fs-13);"
            "font-weight:var(--fw-med);box-sizing:border-box}") in b
    assert (".nx{width:var(--ctl);height:var(--ctl);"
            "min-width:var(--ctl);border-radius:var(--rd-pill);"
            "display:grid;place-items:center;box-sizing:border-box;"
            "flex:none}") in b
    assert ".nx:hover{background:var(--surface-hover);color:var(--ink)}" in b


def test_msg_and_session_inputs():
    b = _block()
    # beauty3 batch2 supersedes the 36px compact desktop size:
    # hover actions are 44px touch targets on both ends.
    assert (".msg .msg-acts button{min-width:var(--ctl);"
            "height:var(--ctl);box-sizing:border-box}") in b
    assert (".jc-sessions input,.jc-room input"
            "{font-size:var(--fs-14)}") in b


def test_chip_font_extended():
    b = _block()
    assert ("#view-chat .chip,#compPanel .chip,#phComp .chip,"
            ".jc-chat-panel .chip,.jc-appr .chip,"
            ".jc-splitprint-root .chip"
            "{font-size:var(--fs-13);box-sizing:border-box}") in b


def test_calendar_and_square_keys():
    b = _block()
    assert ("body .fc .fc-button-group>.fc-button:first-child"
            "{border-radius:var(--rd-12) 0 0 var(--rd-12)!important}") in b
    assert ("body .fc .fc-button-group>.fc-button:last-child"
            "{border-radius:0 var(--rd-12) var(--rd-12) 0!important}") in b
    assert "body .fc .fc-button:disabled{opacity:var(--op-disabled)!important}" in b  # beauty5批27 opacity档
    # react-flow controls styled in lazy org-flow chunk (container rd-12+overflow hidden clips buttons); index must not carry react-flow__ (lazy contract)
    assert ".react-flow__" not in b
    assert ("body .jc-npanel button{min-height:var(--ctl);"
            "box-sizing:border-box}") in b
    # beauty5批24:通知头键32->40px; beauty6批3横向统一再升 ctl44
    # (与 modal-close/全站 ctl 同档, test_beauty6_b3_guards 守新值)
    assert "body .jc-npanel .hd button{min-width:var(--ctl);height:var(--ctl);min-height:var(--ctl)" in b
    assert ".side-brand,.ph-back{border-radius:var(--rd-12)}" in b
    assert (".side-brand:hover,.ph-back:hover"
            "{background:var(--surface-hover)}") in b


def test_no_new_tokens_or_literals():
    b = _block()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", b)
    assert not re.search(r"(?:height|padding|font-size|border-radius)"
                         r":[^;}]*\d+px", b)
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127
