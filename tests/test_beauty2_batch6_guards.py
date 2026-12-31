"""Beauty round 2 batch 6 guards (rows 96-126, 2026-12-25).

Evidence/terminal/voice, menus/popovers (main/space/bot/apps/phone),
emoji/mention/attach/msg-acts, select/segmented, banners, settings
folds/trash/excerpt/apps-extra/roster/comp/card/routine/org/log
expands, space five cards, 3D list, settings deep cards, owner
summary card, work pills, office form; shape and function unchanged,
only inconsistencies measured in before shots converged: pwa install
banner still fixed overlaying chat head (live banner already flow)
-> body flow; roster-collapsed floatbar keys 36 -> ctl44; apps row
ownership acts squeezed inline breaking the two-column grid -> full
row wrap; knowledge ingest/query inputs pinned short by max-width
with scattered buttons -> flex fill; space-card inputs/primary
buttons 45 -> ctl44 fixed height. No new tokens, no new copy.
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
    i = css.index("body>#pwaBanner{position:static")
    return css[i:css.index(".app{display:grid")]


def test_block_after_batch5_before_shell():
    css = _css()
    assert css.index(".nbtn{min-height:var(--ctl);") < css.index("body>#pwaBanner{position:static")
    assert css.index("body>#pwaBanner{position:static") < css.index(".app{display:grid")
    assert "body>#pwaBanner{position:static" in MIRROR.read_text(encoding="utf-8")
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_pwa_banner_flow_and_floatbar_44():
    b = _block()
    assert ("body>#pwaBanner{position:static;transform:none;flex:none;order:-1;"
            "margin:var(--sp-2) auto 0}") in b
    assert (".floatbar button{min-height:var(--ctl);"
            "box-sizing:border-box}") in b


def test_apps_row_ownership_full_row():
    b = _block()
    assert ".jc-apps-row{flex-wrap:wrap}" in b
    assert (".jc-apps-row .jc-card-acts{flex:1 1 100%;"
            "box-sizing:border-box}") in b


def test_knowledge_inputs_fill():
    b = _block()
    assert ('[data-knowledge-area="1"] .set-row>input,'
            '[data-knowledge-area="1"] .set-row>textarea'
            "{flex:1 1 0;width:100%;min-width:0;max-width:none!important;"
            "box-sizing:border-box}") in b
    assert '[data-knowledge-area="1"] .jc-inline-acts{flex-wrap:wrap}' in b


def test_space_card_ctl_height():
    b = _block()
    assert ".sp-card input{height:var(--ctl);box-sizing:border-box}" in b
    assert (".sp-card .btn-p{height:var(--ctl);min-height:var(--ctl);"
            "padding:0 var(--sp-5);box-sizing:border-box}") in b


def test_mobile_mention_clamped():
    b = _block()
    assert ("body.mobile .jc-mention{left:var(--sp-3)!important;"
            "right:var(--sp-3);min-width:0;box-sizing:border-box}") in b


def test_mobile_msg_acts_44():
    b = _block()
    assert ("body.mobile .msg .msg-acts button{min-width:var(--ctl);"
            "height:var(--ctl);box-sizing:border-box}") in b


def test_no_new_tokens_or_literals():
    b = _block()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", b)
    assert not re.search(r"(?:height|padding|font-size|border-radius)"
                         r":[^;}]*\d+px", b)
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127
