"""Beauty round 6 batch 4 guards (all windows / all buttons,
horizontal comparison, shape unchanged).

Measured 2026-12-26 dual-end true-click audit (desktop 1280x900,
mobile 390x844; chat/session/export/print/right-zone/create2+
advanced/work six tabs/connect+subscription/apps/settings five
groups/org), heights on 36/40/44/48/52 tiers except card-like
entries, with five same-role shape splits:
1. Identity cards (leader/member) rd-12 h65 while every other
   card-like selectable (work-empty-entry, avatar option, skill
   tap-card, org node) is rd-16. Same card role, one radius.
2. Chip padding four forms at same h44/fs13/pill: base 8/12,
   phone 8/16, work-tabs 0/16, composer chip 8/8. One padding.
3. Single-line input padding three forms at same h44/rd-12:
   form inputs 0/12, search/modal/connect inputs 12 all round,
   session search 8 all round. One padding (textarea keeps 12).
4. Primary/ghost button padding three forms at same fs15/rd-12:
   page/apps 0/20, modal/create foot 12 all round, refresh
   12/24, modal ghost 0/16. One padding.
5. Card padding split by context: .card 20 all round, but
   settings .card/.set-card 8/20 (same jc-honest card measures
   20 in apps, 8/20 in settings). One card padding.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_b6_identity_card_radius():
    assert ".jc-identity-card{flex:1;display:flex;" \
        "flex-direction:column;align-items:flex-start;" \
        "gap:var(--spx-2);padding:var(--sp-3);" \
        "background:var(--panel);border:1px solid var(--line);" \
        "border-radius:var(--rd-16)" in HOST


def test_b6_chip_one_padding():
    assert "border-radius:var(--rd-pill);padding:0 var(--sp-3);" \
        "font-size:var(--fs-12);cursor:pointer}" in HOST
    assert ".phone .chip{min-height:var(--ctl);" \
        "padding:0 var(--sp-3)}" in HOST
    assert ".work-tabs .chip{min-height:var(--ctl);" \
        "padding:0 var(--sp-3);border-radius:var(--rd-pill)" in HOST
    assert ".phone .comp-in .chip{padding:0 var(--sp-3)}" in HOST


def test_b6_input_one_padding():
    assert ".page input[type=search],.ph-page input[type=search]," \
        ".page input[type=text],.ph-page input[type=text]" \
        "{border:1px solid var(--line);border-radius:var(--rd-12);" \
        "background:var(--raised);padding:0 var(--sp-3);" \
        "font-size:var(--fs-15)" in HOST
    assert ".jc-sessions input{flex:1;min-width:140px;" \
        "padding:0 var(--sp-3);border:1px solid var(--line);" \
        "border-radius:var(--rd-12)}" in HOST
    assert "body .modal input,body .modal select{padding-top:0;padding-bottom:0}" in HOST


def test_b6_primary_ghost_one_padding():
    assert ".btn-p{min-height:var(--ctl);width:100%;" \
        "background:var(--amber);color:var(--on-accent);" \
        "padding:0 var(--sp-5);border-radius:var(--rd-12)" in HOST
    assert ".btn-g{width:100%;padding:0 var(--sp-5);" \
        "border-radius:var(--rd-12)" in HOST
    assert ".jc-create .modal-foot .btn-p{flex:1 1 0;" \
        "min-width:0;box-sizing:border-box;padding:0 var(--sp-5);" in HOST
    assert ".jc-create .modal-foot .btn-g{flex:1 1 0;" \
        "min-width:0;box-sizing:border-box;padding:0 var(--sp-5);" in HOST
    assert ".modal-foot .btn-g{flex:0 0 auto;width:auto;" \
        "min-height:var(--ctl-modal);padding:0 var(--sp-5);" in HOST


def test_b6_card_one_padding():
    assert ".set-card{background:var(--panel);" \
        "border:1px solid var(--line);border-radius:var(--rd-16);" \
        "padding:var(--sp-5)}" in HOST
    assert ".set-wrap .card,.set-wrap .set-card" \
        "{padding:var(--sp-5);margin:0;min-height:0}" in HOST
    assert "padding:var(--sp-2) var(--sp-5)}" not in HOST
