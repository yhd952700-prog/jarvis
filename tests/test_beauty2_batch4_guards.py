"""Beauty round 2 batch 4 guards (rows 46-70, 2026-12-25).

Models catalog/binding, usage, apps/skills/tools, knowledge/files/
calendar, and the modal family (confirm/dispatch/create/draft/staged/
log/space-create/vault/apps/skills/MCP), shape/function unchanged;
only inconsistencies measured in before shots are converged: apps/
skills/tools/vault chip font 12 -> fs-13 (batch-3 spec extended);
vault/modal inputs browser-default 13.33px -> fs-14, textarea square
-> rd-12; apps "view all" square text key -> pill + hover surface;
plain details summaries square -> rd-12; in-page primary/ghost keys
45 -> ctl44 level with chips (modal 48 spec unchanged); create
identity segmented keys 36 -> 44; FullCalendar keys square -> rd-12
fs-13, disabled opacity 1 -> .55 matching the site; subscription
keys fs-15 -> 14; modal primary disabled -> .55. No new design
tokens (ceiling 119 at round2; 127 after beauty4 batch1 motion + batch2 scrollbar tokens), no new copy.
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
    i = css.index("#view-apps .chip,#view-skills .chip")
    return css[i:css.index(".app{display:grid")]


def test_block_after_batch3_before_shell():
    css = _css()
    assert css.index(".dnd-cols{display:grid;") < css.index("#view-apps .chip,#view-skills .chip")
    assert css.index("#view-apps .chip,#view-skills .chip") < css.index(".app{display:grid")
    assert "#view-apps .chip,#view-skills .chip" in MIRROR.read_text(encoding="utf-8")
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_chip_and_input_fonts():
    b = _block()
    assert ("#view-apps .chip,#view-skills .chip,#view-tools .chip,"
            "#view-vault .chip,#view-channels .chip,#phAppsWrap .chip,"
            "#phSkillsWrap .chip,#phToolsWrap .chip,#phVaultWrap .chip,"
            "#phChannelsWrap .chip"  # ci16 b10 channels page
            "{font-size:var(--fs-13);box-sizing:border-box}") in b
    assert ("#view-vault input,#view-vault select,#view-vault textarea,"
            "#phVaultWrap input,#phVaultWrap select,"
            "#phVaultWrap textarea,#modal input,#modal select,"
            "#modal textarea{font-size:var(--fs-14)}") in b
    assert ("#view-vault textarea,#modal textarea"
            "{border:1px solid var(--line);"
            "border-radius:var(--rd-12);background:var(--panel);"
            "padding:var(--sp-3);box-sizing:border-box}") in b


def test_square_keys_rounded():
    b = _block()
    assert ("button.jc-apps-all{border-radius:var(--rd-pill);"
            "padding:0 var(--sp-3);box-sizing:border-box}") in b
    assert ("button.jc-apps-all:hover{background:var(--surface-hover);"
            "color:var(--ink)}") in b
    assert "details>summary{border-radius:var(--rd-12)}" in b
    assert (".fc-button{border-radius:var(--rd-12);"
            "font-size:var(--fs-13);box-sizing:border-box}") in b


def test_key_heights_and_disabled():
    b = _block()
    assert ("#view-apps .btn-p,#view-skills .btn-p,#view-tools .btn-p,"
            "#view-vault .btn-p,#view-apps .btn-g,#view-vault .btn-g,"
            "#phAppsWrap .btn-p,#phSkillsWrap .btn-p,"
            "#phToolsWrap .btn-p,#phVaultWrap .btn-p,"
            "#phAppsWrap .btn-g,#phVaultWrap .btn-g"
            "{height:var(--ctl-modal);min-height:var(--ctl-modal);"
            "box-sizing:border-box;padding-top:0;"
            "padding-bottom:0}") in b
    # 身份胶囊已由修复批A2小卡取代,旧分段规则不得残留
    assert "jc-identity-seg" not in b
    assert ".fc-button:disabled{opacity:var(--op-disabled)}" in b
    assert "#view-models .sub-btn{font-size:var(--fs-14)}" in b
    assert "#modal .btn-p:disabled{opacity:var(--op-disabled)}" in b
    assert ("#modal .jc-block-btn{height:var(--ctl-modal);"
            "min-height:var(--ctl-modal);box-sizing:border-box;"
            "padding-top:0;padding-bottom:0}") in b


def test_no_new_tokens_or_literals():
    b = _block()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", b)
    assert not re.search(r"(?:height|padding|font-size|border-radius)"
                         r":[^;}]*\d+px", b)
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127
