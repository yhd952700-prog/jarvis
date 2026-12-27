"""Beauty6 b30: Hughes screenshot defects first (welcome / first-Bot
chat / right workspace).

Measured before: welcome steps 124/118/250px unequal, mascot 84px;
first-Bot chat card top-biased (margin sp-8), suggestion chips
content-width unequal, chat tool pills sp-10 vs ctl elsewhere;
right six keys grid 1fr but nowrap min-content could squeeze
unequal, card gaps mixed sp-2/sp-3. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b30_screenshot_defects_recorded():
    for marker in ("b30", "欢迎页", "聊天框", "右侧", "等宽"):
        assert marker in CHECKLIST, marker


def test_b30_welcome_steps_equal_mascot_present():
    assert ".empty-brand{width:calc(var(--ctl)*2 + var(--sp-2));height:calc(var(--ctl)*2 + var(--sp-2))" in INDEX
    assert (".empty-create .empty-steps{display:grid;grid-template-columns:repeat(3,1fr);"
            "width:min(640px,100%);margin-inline:auto}") in INDEX


def test_b30_chat_card_centered_chips_equal_tools_unified():
    assert ".stream .work-empty{margin-top:clamp(var(--sp-4),16vh,calc(var(--sp-10)*4))}" in INDEX
    assert (".stream .work-empty-suggest{display:grid;"
            "grid-template-columns:repeat(3,1fr);width:100%}") in INDEX
    assert ".jc-chat-tools .jc-tool-pill{min-height:var(--ctl)}" in INDEX


def test_b30_right_six_keys_equal_card_gaps_unified():
    assert ".comp .bc-acts button{width:100%;min-width:0;box-sizing:border-box}" in INDEX
    assert ".comp .bc-sec{margin-top:var(--sp-3)}" in INDEX
