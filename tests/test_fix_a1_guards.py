"""Fix batch A1 guards (34-item 2+4, 2026-12-26).

2: welcome steps must not look tappable while dead: step 1 acts
(create CEO), step 2 acts (connect model), step 3 states why it
waits (create CEO first). 4: right-zone six keys on empty roster
state the reason, refresh included; no fake enabled buttons.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLANDS = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_2_welcome_steps_no_dead_pills():
    assert "empty-step-link" in ISLANDS
    # step 1 is a real create action, not a dead pill
    assert ISLANDS.count("bridge.onCreate()") >= 2
    assert "<b>1</b>创建 CEO" in ISLANDS
    # step 3 explains the wait instead of looking tappable
    assert "先创建 CEO" in ISLANDS
    assert "empty-step-wait" in ISLANDS


def test_4_right_keys_state_reason():
    # ci55: right-zone empty state + compare title carry the reason
    assert "创建员工后，这里显示全员的电脑状态" in HOST or "还没有员工，创建后这里是他的电脑" in HOST
    assert 'bc.title="至少要有两位员工才能分屏对比，先创建第二位员工"' in HOST
