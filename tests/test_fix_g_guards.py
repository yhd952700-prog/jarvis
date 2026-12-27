"""Fix batch G guards (34-item 23, 2026-12-26).

23: connect-apps catalogue was a huge brand wall (78 cards /
76 connect buttons on first view), no search-first or
recommended-first ordering for a one-person owner, and the
unconnected state was not stated at top. Fix: unconnected
stated at top, search is the first control, default view shows
recommended first only; the rest is reached by search or a
category pill (capability kept, wall gone).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSX = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text(
    encoding="utf-8")
PAGE = TSX[TSX.find("function AppsPage"):]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_23_unconnected_stated_at_top_search_first():
    note = PAGE.find("还没连接后端：连接状态以连接后为准")
    search = PAGE.find("jc-apps-q")
    pills = PAGE.find("jc-apps-pills")
    assert 0 < note < search < pills


def test_23_recommended_first_default_no_brand_wall():
    # Hughes 2026-12-27 supersedes skip-the-wall: 全部 means all
    # rows shown (scroll), never sliced; recommended is its own
    # first section and categories always render below it
    # (b39 guard pins the same form).
    assert 'sec("为你推荐",recApps,"__rec")' in HOST
    assert "var recOnly=" in HOST
    assert "if(recOnly){" in HOST
    assert "if(!recOnly){" not in HOST
    # search / category / filter still reach every app
    assert "pool=APPS.filter" in HOST


def test_23_hint_and_en_mirror():
    assert "先连推荐的" in PAGE
    en = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                    .read_text(encoding="utf-8"))
    assert any("先连推荐的" in k for k in en)
