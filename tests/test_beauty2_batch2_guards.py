"""Beauty round 2 batch 2 guards (rows 14-27 settings, 2026-12-25).

Settings five groups + deep layer, shape/function unchanged; only
inconsistencies measured in before shots are converged, scoped under
.set-wrap so other surfaces keep their own specs:
nav keys 45->ctl44; fold headers adv-fold(73)/jc-adv(47) unified to
ctl-lg52 border-box; input/select/textarea browser-default 13.33px
font -> fs-14 (set-btn tier); usage chips fs-12 -> fs-13; set-btn
disabled .45 -> foundation .55; jc-adv run key 45/fs15 -> 44/fs14;
status tags -> ctl-sm36, vault-badge fs-11 -> fs-12; approval-tier
select narrow strip -> control-column equal width; four states adopt
the .jc-state spec (empty/error inline, jc-empty-line, p35 offline
note, audit bc-note, empty-state) as dashed rd-16 containers.
No new design tokens (ceiling 119 at round2; 127 after beauty4 batch1 motion + batch2 scrollbar tokens), no new copy.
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
    i = css.index(".set-wrap .set-nav button{height:var(--ctl);")
    return css[i:css.index(".app{display:grid")]


def test_block_after_foundation_before_shell():
    css = _css()
    assert css.index(':where(button,a,summary,input,select,textarea,[role="button"],[tabindex]){transition:') < css.index(".set-wrap .set-nav button{height:var(--ctl);")
    assert css.index(".set-wrap .set-nav button{height:var(--ctl);") < css.index(".app{display:grid")
    # both shipped copies carry the identical block
    assert ".set-wrap .set-nav button{height:var(--ctl);" in MIRROR.read_text(encoding="utf-8")
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_nav_and_fold_headers_unified():
    b = _block()
    assert (".set-wrap .set-nav button{height:var(--ctl);"
            "min-height:var(--ctl);padding:0 var(--sp-4);"
            "box-sizing:border-box}") in b
    assert (".set-wrap .adv-fold>summary,"
            ".set-wrap details.jc-adv>summary{min-height:var(--ctl-lg);"
            "box-sizing:border-box;padding:var(--sp-2) var(--sp-4)}") in b
    assert ".set-wrap details.jc-adv>summary{font-size:var(--fs-14)}" in b


def test_control_font_and_disabled_tiers():
    b = _block()
    assert (".set-wrap input,.set-wrap select,.set-wrap textarea"
            "{font-size:var(--fs-14)}") in b
    # beauty6 b1/b4 chip unify supersedes: fs-13 + fw-med + nowrap
    assert (".set-wrap .chip{font-size:var(--fs-13);"
            "font-weight:var(--fw-med);box-sizing:border-box;"
            "white-space:nowrap;flex:none}") in b
    assert ".set-wrap .set-btn:disabled{opacity:var(--op-disabled)}" in b  # beauty5批27 opacity档
    assert (".set-wrap .jc-adv-run{height:var(--ctl);"
            "min-height:var(--ctl);padding:0 var(--sp-5);"
            "font-size:var(--fs-14);box-sizing:border-box}") in b


def test_tags_and_approval_select():
    b = _block()
    assert (".set-wrap .set-tag,.set-wrap .set-state-badge,"
            ".set-wrap .vault-badge{display:inline-flex;align-items:center;"
            "min-height:var(--ctl-sm);padding:0 var(--sp-3);"
            "font-size:var(--fs-12);box-sizing:border-box}") in b
    assert ".set-wrap #apprTierIsland{flex:1 1 0;display:flex;min-width:0}" in b
    assert (".set-wrap #apprTierIsland select{flex:1 1 0;min-width:0;"
            "min-height:var(--ctl)}") in b


def test_four_states_adopt_jc_state_spec():
    b = _block()
    assert ('.set-wrap p[data-jc-state="empty"],'
            '.set-wrap p[data-jc-state="error"],'
            ".set-wrap .jc-empty-line,.set-wrap .bc-note{text-align:center;"
            "padding:var(--sp-5);border:1px dashed var(--border-strong);"
            "border-radius:var(--rd-16);background:var(--panel)") in b
    assert ('.set-wrap p[data-jc-state="error"]'
            "{border-color:var(--err-tint-25);"
            "background:var(--kind-error-bg);color:var(--red)}") in b
    # beauty5批25 p35-note双壳合并单源: 有效壳 paper/line/rd-12
    assert (".set-wrap .p35-note{background:var(--paper);"
            "border:1px solid var(--line);border-radius:var(--rd-12);"
            "padding:var(--sp-3) var(--sp-4);margin:0 0 var(--sp-3)}") in _css()
    assert (".set-wrap .empty-state{border:1px dashed "
            "var(--border-strong);border-radius:var(--rd-16);"
            "background:var(--panel)}") in b
    assert (".set-wrap .empty-state h2,.set-wrap .empty-state h3"
            "{font-size:var(--fs-15);font-weight:var(--fw-med)}") in b


def test_no_new_tokens_or_literals():
    b = _block()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", b)
    assert not re.search(r"(?:height|padding|font-size|border-radius)"
                         r":[^;}]*\d+px", b)
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127
