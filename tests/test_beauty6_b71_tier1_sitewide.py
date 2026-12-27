"""beauty6-b71 guards: first-echelon beautify applied sitewide.

Hughes nodded 2026-12-27 06:11 PST on the button + first-echelon
comparison ("好的 看起来不错"). Items 001-006 of the 186 checklist /
01-06 of the beauty-70 checklist go sitewide: buttons (equal height,
same radius, hover, press shrink, focus ring, clear disabled), font
three tiers, cards, status capsules, avatars, thin scrollbar.
Position/layout/shape/names unchanged. Queued after this batch, not
done here: button rename 32 groups (Hughes nodded 06:16), position/
spacing (nodded 06:16), layout comparison, shape comparison,
navigation comparison -- each waits its own nod/turn.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
BEAUTY = ROOT / "docs/BEAUTY-70-CHECKLIST-20261227.md"
MASTER = ROOT / "docs/MASTER-186-CHECKLIST-20261227.md"


def _tier1():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b71" in host
    return host.split("beauty6-b71", 1)[1].split("</style>", 1)[0]


def test_buttons_hover_press_focus_disabled():
    css = _tier1()
    assert ".btn-p" in css and ".btn-g" in css and ".chip" in css
    assert ":hover" in css and ":active" in css
    assert "transform:scale(.97)" in css
    assert ":focus-visible" in css
    assert ":disabled" in css and "cursor:not-allowed" in css
    assert "border-radius:var(--rd-12)" in css
    assert "min-height:var(--ctl)" in css  # equal height, touch-safe


def test_font_card_capsule_avatar_scrollbar():
    css = _tier1()
    # font three tiers 18/14/12 via existing tokens
    assert "var(--fs-18)" in css and "var(--fs-14)" in css
    assert "var(--fs-12)" in css
    # cards unified radius/shadow/padding
    assert "border-radius:var(--rd-16)" in css
    assert "box-shadow:var(--shadow-card)" in css
    assert "padding:var(--sp-5)" in css
    # status capsules one component shape with dot
    assert ".set-state-badge" in css and ".state-badge" in css
    assert "border-radius:var(--rd-pill)" in css
    # avatar base/outline + online dot
    assert ".face" in css and "box-shadow:0 0 0 1px var(--line)" in css
    # thin scrollbar
    assert "scrollbar-width:thin" in css
    assert "::-webkit-scrollbar{width:6px" in css


def test_checklists_honestly_ticked():
    beauty = BEAUTY.read_text(encoding="utf-8")
    master = MASTER.read_text(encoding="utf-8")
    for n in range(1, 7):
        assert f"- [x] 0{n} " in beauty
        assert f"- [x] 00{n} " in master
    assert "b71" in master
    # queued items recorded, not claimed done here
    assert "改名" in master and "位置" in master
