"""beauty6-b79 five-look: apps pills chip not cut at edge, skill cards
no empty tall bottom, apps category rows tight."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def _b79():
    h=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
    assert "beauty6-b79" in h
    return h.split("beauty6-b79",1)[1].split("</style>",1)[0]
def test_apps_pills_wrap_no_cut():
    c=_b79()
    assert ".jc-apps-pills{flex-wrap:wrap;overflow:visible}" in c
    assert "mask-image" in c  # mobile scroll fade affordance
def test_skill_card_no_empty_tall():
    c=_b79(); assert ".jc-skill-card{min-height:0" in c
def test_apps_section_rows_tight():
    c=_b79(); assert "#view-apps .page section" in c or "#appsWrap section" in c
def test_mobile_crumb_visible_view_picks_visible():
    h=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
    seg=h.split("function visibleView()",1)[1][:500]
    assert "getClientRects" in seg  # not first .on in DOM (desktop chat steals mobile)
def test_back_hidden_when_no_history():
    h=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
    assert "jc-crumb-back" in h and "stack.length?\"\":\"none\"" in h
