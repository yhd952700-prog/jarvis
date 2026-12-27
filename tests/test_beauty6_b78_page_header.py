"""beauty6-b78: nine pages no header box/big title, one-line crumb;
breadcrumb single-source from visible view, chat home no crumb/top blank."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
HOST=ROOT/"ui2-clean/index.html"
def _h(): return HOST.read_text(encoding="utf-8")
def test_no_big_title_nine_pages():
    h=_h()
    for v in ["work","org","settings","vault","apps","skills","tools","channels","models"]:
        seg=h.split(f'id="view-{v}"',1)[1][:300]
        assert "<h2>" not in seg, v
    for v in ["work","org","vault","apps","skills","tools","channels","models"]:
        seg=h.split(f'id="ph-{v}"',1)[1][:300]
        assert "<h2>" not in seg, v
    assert "<h1>设置</h1>" not in h
def test_b78_one_line_header_css():
    h=_h(); assert "beauty6-b78" in h
    c=h.split("beauty6-b78",1)[1].split("</style>",1)[0]
    assert ".jc-crumb-act" in c and ".page{padding-top:var(--sp-2)}" in c
def test_breadcrumb_single_source_visible_view():
    h=_h()
    seg=h.split("unified back + breadcrumb",1)[1][:9000]
    assert "beauty6-b78" in seg and "visibleView" in seg and "visibleView" in seg and "setTimeout(paint,80)" in seg
    assert 'cur==="chat"' in seg  # chat home: no breadcrumb, no top blank row
