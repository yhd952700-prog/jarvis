"""Fix batch J guards (34-item 32, 2026-12-26).

32: 未连接后端 repeated on nearly every card/page. One global
state (left-top 连接本机后端 entry) + per-card only where it
changes what the owner can do. Cards keep the actionable
consequence ("任务连接后显示") without repeating the global
fact as a bold title on every card; the right zone no longer
stacks it six times on one screen.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
STATE = (SRC / "state-island.tsx").read_text(encoding="utf-8")
COMPUTER = (SRC / "computer-island.tsx").read_text(encoding="utf-8")
SKILLS = (SRC / "skills-island.tsx").read_text(encoding="utf-8")
SESSION = (SRC / "session-island.tsx").read_text(encoding="utf-8")
TASK = (SRC / "task-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_32_card_state_no_repeated_global_title():
    # NotConnectedState no longer defaults to a bold 未连接后端
    # title on every card; callers pass a title only when the
    # surface itself is the actionable place (terminal).
    assert 'title = "未连接后端"' not in STATE
    assert 'title="终端未连接"' in COMPUTER
    # terminal chip says the consequence, not the global fact
    assert '!snap.live ? "连接后可用"' in COMPUTER


def test_32_right_zone_permission_lines_not_stacked():
    assert "未连接后端，权限未同步" not in INDEX
    assert "未连接后端，审批未同步" not in INDEX
    assert "权限未同步（连接后同步）" in INDEX
    assert "审批未同步（连接后同步）" in INDEX
    # the one global entry stays
    assert "连接本机后端" in INDEX


def test_32_builtin_cards_one_section_note_not_per_card():
    assert '<span className="chip">{!live ? "未连接后端"' not in SKILLS
    # Hughes 2026-12-27: built-ins default ON, one section note
    # (switch persisted on-device), still no per-card repetition.
    assert "{!live && <p className=\"sub\">开关先存这台设备，刷新不丢。</p>}" in SKILLS  # ci23 dedup exact, one section note
    # session/task surfaces keep consequence, drop the prefix
    assert "未连接后端：会话只存本机" not in SESSION
    assert "会话只存本机；连接后显示后端会话" in SESSION
    assert "未连接后端：拖动只改本机数据" not in TASK
    assert "未连接后端：这是本机任务" not in TASK
