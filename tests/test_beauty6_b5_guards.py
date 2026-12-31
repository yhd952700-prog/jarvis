"""Beauty round 6 batch 5 guards (all windows / all buttons,
horizontal comparison, shape unchanged).

Measured 2026-12-26 dual-end true-click audit (desktop 1280x900,
mobile 390x844; chat/session/export/print/right-zone/create2+
advanced/connect+subscription/apps/settings five groups/org),
heights on 36/40/44/48/52 tiers except card-like entries, with
six same-role shape splits:
1. Search input padding: skills search 0/16 (jc-sk-q sp-4)
   while apps/settings search measure 0/12; jc-apps-q source
   also sp-4 masked by .page search rule. One padding.
2. Connect form single-line inputs padding 12 all round
   (.mh input) while modal/page single-line inputs 0/12.
   One padding (textarea keeps 12).
3. Primary/ghost residual padding: empty-state/org-empty
   primary 12/24 (refresh measured), sp-row/avatar-actions
   12/20, while modal/page primary/ghost 0/20. One padding.
4. Apps/skills/tools/vault primary/ghost height 44 (id rule
   eats .page ctl-modal) while page/modal primary 48
   (add-connector h44 beside refresh/create h48). One tier.
5. Select trigger font-weight inherits context: create
   jf-select fw700 while connect jf-select fw400, same
   component beside fw400 inputs. One weight.
6. Split/print bar chip rd-12 pad 0/16 (.jc-sp .chip) while
   every other chip pill pad 0/12 at same h44/fs13.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_b6_search_input_one_padding():
    assert ".jc-sk-q{flex:1;min-width:220px;min-height:var(--ctl);" \
        "border:1px solid var(--line);border-radius:var(--rd-12);" \
        "padding:0 var(--sp-3)" in HOST
    assert ".jc-apps-q{flex:1;min-width:220px;min-height:var(--ctl);" \
        "border:1px solid var(--line);border-radius:var(--rd-12);" \
        "padding:0 var(--sp-3)" in HOST


def test_b6_connect_input_one_padding():
    assert '.mh input:not([type="checkbox"]){box-sizing:border-box;' \
        "width:100%;border:1px solid var(--line);" \
        "border-radius:var(--rd-12);padding:0 var(--sp-3)" in HOST
    assert ".mh textarea{box-sizing:border-box;width:100%;" \
        "border:1px solid var(--line);border-radius:var(--rd-12);" \
        "padding:var(--sp-3)" in HOST


def test_b6_primary_ghost_residual_one_padding():
    assert ".empty-state .btn-p{min-height:var(--ctl-modal);" \
        "line-height:var(--lh-snug);padding:0 var(--sp-5)}" in HOST
    assert ".org-empty-guide .btn-p{min-height:var(--ctl-modal);" \
        "padding:0 var(--sp-5);border-radius:var(--rd-12)}" in HOST
    assert ".sp-row .btn-p{flex:none;width:auto;" \
        "padding:0 var(--sp-5)}" in HOST
    assert ".jc-avatar-actions .btn-g,.jc-avatar-actions .btn-p" \
        "{width:auto;padding:0 var(--sp-5);min-height:var(--ctl)}" in HOST


def test_b6_apps_primary_height_tier():
    assert "#view-apps .btn-p,#view-skills .btn-p,#view-tools .btn-p," \
        "#view-vault .btn-p,#view-apps .btn-g,#view-vault .btn-g," \
        "#phAppsWrap .btn-p,#phSkillsWrap .btn-p," \
        "#phToolsWrap .btn-p,#phVaultWrap .btn-p," \
        "#phAppsWrap .btn-g,#phVaultWrap .btn-g" \
        "{height:var(--ctl-modal);min-height:var(--ctl-modal);" \
        "box-sizing:border-box;padding-top:0;padding-bottom:0}" in HOST


def test_b6_select_one_weight():
    assert ".jf-select{display:inline-flex;align-items:center;" \
        "justify-content:space-between;gap:var(--sp-2);width:100%;" \
        "min-height:var(--ctl);border:1px solid var(--line);" \
        "border-radius:var(--rd-12);padding:0 var(--sp-8) 0 var(--sp-3);" \
        "background:var(--raised);color:var(--ink);font:inherit;" \
        "font-size:var(--fs-14);font-weight:var(--fw-normal)" in HOST


def test_b6_splitprint_chip_one_shape():
    assert ".jc-sp .chip{min-height:var(--ctl);display:inline-flex;" \
        "align-items:center;justify-content:center;" \
        "border-radius:var(--rd-pill);padding:0 var(--sp-3);" \
        "box-sizing:border-box}" in HOST
