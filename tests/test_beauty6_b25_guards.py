"""Beauty6 b25: Hughes圈缺陷第一位.

点菜单「工作」变创建Bot: desktop NAV used view="work" and
show("work") maps to chat (empty roster = create-Bot face), while
mobile already used "work-tasks". Desktop NAV must use work-tasks
so 工作只进工作页, 创建只从创建入口.
日历空框: empty calendar must not render the huge FullCalendar
empty list; show empty-state with 新建日程 next step, single
offline note (no duplicate), uniform fc keys with readable
today button, page title follows calendar tab (独立入口感).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
ORG = (ROOT / "frontend/src/workbench/nav-island.tsx").read_text(  # ci22 b76 NAV
    encoding="utf-8")
CAL = (ROOT / "frontend/src/workbench/calendar-island.tsx").read_text(
    encoding="utf-8")


def test_b25_work_menu_goes_to_work_page_not_create():
    assert '{ view: "work-tasks", label: "工作" }' in ORG
    assert '{ view: "work", label: "工作" }' not in ORG
    # active state: current view id is "work" on the work page
    assert '(n.view === "work-tasks" && snap.current === "work")' in ORG


def test_b25_calendar_empty_state_not_huge_box():
    # ci17/b39: real month grid always; empty day uses jc-empty-line
    assert "jc-empty-line" in CAL
    assert "这一天没有日程。点下面新建日程，它会标到月历格里。" in CAL
    assert "新建日程" in CAL
    # duplicate offline note removed: only the header note remains
    assert CAL.count("还没连接后端") == 1


def test_b25_calendar_keys_and_title():
    assert ".jc-cal .fc .fc-button{min-height:var(--ctl)" in INDEX
    assert "fc-today-button:disabled" in INDEX
    # page title follows calendar tab
    assert "jcWorkTitle" in INDEX
