"""Fix batch I guards (34-item 29/30/31, 2026-12-26).

29: mobile menu 工作 mapped back to the empty chat home
    (phShow "work" -> "chat"); work tabs were reachable only
    via 日历. The mobile menu now goes to work-tasks, which
    phShow maps to the ph-work view with its tabs.
30: mobile top bar crowded (settings/space/search/create)
    and settings duplicated the menu entry. The gear leaves
    the top bar; 设置 stays in the menu sheet (one entry).
31: mobile empty home pinned mascot+welcome+buttons to the
    top with a huge empty middle below. The empty note now
    fills the list height and centres its content.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOBILE = (ROOT / "frontend/src/workbench/mobile-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_29_mobile_work_menu_reaches_work_tabs():
    assert '["work-tasks", "工作"]' in MOBILE
    assert '["work", "工作"]' not in MOBILE
    # phShow maps work-tasks -> ph-work view; menu highlight
    # must still light 工作 while phView == "work".
    assert 'if(v==="work-tasks")v="work"' in INDEX
    assert 'snap.currentView === "work"' in MOBILE


def test_30_mobile_top_bar_no_duplicate_settings():
    head = MOBILE[MOBILE.find("MobileHeadView"):MOBILE.find("MobileFootView")]
    assert "ph-settings-btn" not in head
    assert "onSettings" not in MOBILE
    # settings remains reachable once, via the menu sheet
    assert '["settings", "设置"]' in MOBILE
    # remaining top-bar controls: space / search / create
    assert "space-sel" in head and "jc-search-btn" in head
    assert "create-plus" in head


def test_31_mobile_empty_home_centred_not_top_pinned():
    assert ("body.mobile .roster-empty-note{min-height:100%;"
            "display:flex;flex-direction:column;"
            "justify-content:center") in INDEX
