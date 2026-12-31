"""beauty6-b77 click audit round3: checker defects fix.
手机设置高亮误导/设置卡断行/左栏截断/米黄清爽/手机说明去重."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=ROOT/"ui2-clean/index.html"
def _b77():
    h=HOST.read_text(encoding="utf-8"); assert "beauty6-b77" in h
    return h.split("beauty6-b77",1)[1].split("</style>",1)[0]
def test_fresh_not_beige():
    h=HOST.read_text(encoding="utf-8")
    assert "--paper:#eae1cd" not in h and "--paper:#f4f6f8" in h
def test_left_no_truncate():
    c=_b77(); assert ".side-head .space-sel{min-width:104px" in c
def test_settings_cards_no_awkward_wrap():
    c=_b77(); assert "#experimentsWrap .app-card" in c and "flex-direction:column" in c and "white-space:nowrap" in c
def test_mobile_one_explanation():
    c=_b77(); assert "body.mobile .roster-empty-note::before" in c
def test_nav_highlight_from_view_var():
    h=HOST.read_text(encoding="utf-8")
    seg=h.split("function renderNav",1)[1][:500]
    assert "beauty6-b77" in seg and "view===" in seg
def test_page_header_compact_nine_pages():
    c=_b77(); assert ".page{padding:var(--sp-4) var(--sp-6) var(--sp-6);max-width:1180px" in c and ".page h2{line-height:var(--lh-tight);margin:0 0 var(--sp-2)}" in c  # b78 one-line header exact
