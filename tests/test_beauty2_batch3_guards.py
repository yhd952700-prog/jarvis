"""Beauty round 2 batch 3 guards (rows 28-45, 2026-12-25).

Work/task/org/space/profile/models, shape/function unchanged; only
inconsistencies measured in before shots are converged: the drag
board's dnd-* classes previously had zero CSS (bare columns/cards/
handle/employee strip) and now carry token specs; task-open keys
27/32 -> ctl44/fs-14, table sort keys 36/fs-12 -> 44/fs-13, table
checkboxes 13 -> ico20; jc-adv fold/run 45/fs-15 -> ctl-lg52/44
fs-14 (batch-2 settings spec extended to task/org panels); input/
textarea browser-default 13.33px -> fs-14, textarea square -> rd-12;
chip fs-12 -> 13, status tags -> ctl-sm36; fold summaries square ->
rd-12; space member rows/chips -> 44; connect inputs 46 -> 44,
other-subscription square -> pill; empty/error adopt .jc-state spec.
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
    i = css.index(".dnd-cols{display:grid;")
    return css[i:css.index(".app{display:grid")]


def test_block_after_batch2_before_shell():
    css = _css()
    assert css.index(".set-wrap .set-nav button{height:var(--ctl);") < css.index(".dnd-cols{display:grid;")
    assert css.index(".dnd-cols{display:grid;") < css.index(".app{display:grid")
    assert ".dnd-cols{display:grid;" in MIRROR.read_text(encoding="utf-8")
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_board_dnd_classes_styled():
    b = _block()
    assert ".dnd-cols{display:grid;" in b
    assert (".dnd-col{border:1px solid var(--line);"
            "border-radius:var(--rd-16);background:var(--panel);"
            "padding:var(--sp-3);min-width:0}") in b
    assert ".dnd-col.is-over{border-color:var(--border-strong);" in b
    assert (".dnd-card{border:1px solid var(--line);"
            "border-radius:var(--rd-12);background:var(--raised);") in b
    assert (".dnd-handle{flex:none;width:var(--ctl);height:var(--ctl);"
            "min-height:var(--ctl);") in b
    assert "border-radius:var(--rd-8);background:transparent;" in b
    assert (".dnd-emp{display:inline-flex;align-items:center;"
            "min-height:var(--ctl);") in b
    assert (".dnd-col-note{text-align:center;padding:var(--sp-4);"
            "border:1px dashed var(--border-strong);") in b
    assert (".dnd-error{border:1px dashed var(--err-tint-25);"
            "border-radius:var(--rd-12);"
            "background:var(--kind-error-bg);color:var(--red);") in b


def test_task_keys_and_checkbox_unified():
    b = _block()
    assert ("#view-work .work-task-open,#phone .work-task-open"
            "{min-height:var(--ctl);"
            "font-size:var(--fs-14);box-sizing:border-box}") in b
    assert ("#view-work .jc-th-sort,#phone .jc-th-sort"
            "{min-height:var(--ctl);"
            "font-size:var(--fs-13);box-sizing:border-box}") in b
    # beauty3 batch1: checkbox unified to 44px touch target (ctl token),
    # scoped work/org/phone/settings/modal + global rule, custom box via ::before
    assert ('#view-work input[type="checkbox"],'
            '#view-org input[type="checkbox"],'
            '#phone input[type="checkbox"],'
            '#view-settings input[type="checkbox"],'
            '.modal input[type="checkbox"]{appearance:none;'
            "-webkit-appearance:none;width:var(--ctl);height:var(--ctl);"
            "min-height:var(--ctl);margin:0;padding:var(--sp-3);") in b


def test_action_panel_and_control_fonts():
    b = _block()
    assert ("#view-work details.jc-adv>summary,#view-org "
            "details.jc-adv>summary,#phone details.jc-adv>summary"
            "{min-height:var(--ctl-lg);"
            "box-sizing:border-box;padding:var(--sp-2) var(--sp-4);"
            "border-radius:var(--rd-12);font-size:var(--fs-14)}") in b
    assert (".jc-adv .jc-adv-run{height:var(--ctl);"
            "min-height:var(--ctl);padding:0 var(--sp-5);"
            "font-size:var(--fs-14);box-sizing:border-box}") in b
    assert "#view-work textarea,#phone textarea,#view-org textarea" in b
    assert "border-radius:var(--rd-12);background:var(--panel);" in b
    assert (".bc-dgroup>summary,details.adv>summary,"
            "details.adv-sub>summary{border-radius:var(--rd-12);"
            "font-size:var(--fs-14)}") in b


def test_chips_tags_space_connect():
    b = _block()
    assert ("#view-work .chip,#phone .chip,#view-org .chip,"
            "#view-models .chip,"
            ".jc-profile .chip{font-size:var(--fs-13);"
            "font-weight:var(--fw-med);box-sizing:border-box}") in b  # beauty6 chip unify
    assert ("#view-work .set-tag,#phone .set-tag{display:inline-flex;"
            "align-items:center;"
            "min-height:var(--ctl-sm);padding:0 var(--sp-3);"
            "font-size:var(--fs-12);box-sizing:border-box}") in b
    assert ".sp-member{min-height:var(--ctl);box-sizing:border-box}" in b
    assert (".sp-chip{min-height:var(--ctl);display:inline-flex;"
            "align-items:center;box-sizing:border-box}") in b
    assert ("#view-models input{min-height:var(--ctl);"
            "box-sizing:border-box}") in b
    assert (".jc-sub-other{min-height:var(--ctl);"
            "border-radius:var(--rd-pill);") in b
    assert ("#view-work .empty-state,#phone .empty-state,"
            "#view-space .empty-state{"
            "border:1px dashed var(--border-strong);"
            "border-radius:var(--rd-16);background:var(--panel)}") in b


def test_no_new_tokens_or_literals():
    b = _block()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", b)
    # grid column floor is a layout literal, not a control spec
    b2 = b.replace("minmax(220px,1fr)", "minmax(0,1fr)")
    assert not re.search(r"(?:height|padding|font-size|border-radius)"
                         r":[^;}]*\d+px", b2)
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127
