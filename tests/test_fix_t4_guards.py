"""Fix batch T4 guards (three-bot 8,10,11 member surface).

8 member starters are member-shaped and duty-based, not lead/CEO
  matters (no approvals/reporting-the-team chips);
10 member right zone shows the narrower member scope (own tasks
  only, important/outbound actions need approval; takeover/stop/
  terminal are Hughes's controls, not the member's own permission);
11 escalate-to-lead entry exists in starters and right zone and
  really switches to the boss chat (honest toast when no boss).
CEO/lead surfaces unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
COMPUTER = (SRC / "computer-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_t4_member_suggestions_duty_based():
    assert "汇报我手头工作的进度" in INDEX
    assert "按我的职责" in INDEX  # duty text drives the plan chip
    assert "请示负责人" in INDEX
    # escalate chip is a real entry (switch to boss), not a message
    assert 't==="请示负责人"' in INDEX
    # CEO/lead starters unchanged; old generic member chips gone
    assert '"汇报全部空间的情况","看各空间待批准的事"' in INDEX
    assert '"汇报本空间成员的状态","列本空间今天的工作计划"' in INDEX
    assert '"汇报现在的情况","列今天的工作计划","看待批准的事"' not in INDEX
    for zh in ("汇报我手头工作的进度", "请示负责人", "成员工作面"):
        assert zh in EN, zh


def test_t4_member_card_scope_visible():
    assert "memberRollup" in INDEX  # snapshot carries it
    assert "memberRollup" in COMPUTER
    assert "成员工作面" in COMPUTER
    # narrower scope stated plainly
    assert "只处理派给自己的任务" in COMPUTER
    assert "对外发送和重要动作先经批准" in COMPUTER
    assert "是 Hughes 的控制键" in COMPUTER
    # escalate entry in right zone, real action
    assert 'onAction("member-escalate")' in COMPUTER
    assert 'kind==="member-escalate"' in INDEX


def test_t4_escalate_switches_to_boss():
    # boss resolution + real chat switch, honest when no boss exists
    assert "memberBoss" in INDEX
    assert "pick(boss.id)" in INDEX
    assert "还没有负责人" in INDEX
