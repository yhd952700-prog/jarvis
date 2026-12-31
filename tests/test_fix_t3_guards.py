"""Fix batch T3 guards (three-bot 4,6 lead workspace).

4 lead without a Space gets an assign/create-Space prompt in chat
  starters and right zone until assigned; creating a Space with the
  lead selected really assigns (companyId), so the prompt disappears;
6 lead surface is lead-shaped: member list, dispatch-to-member entry
  prefilled with the member (not the lead itself), Space task
  roll-up honest empty. CEO/member surfaces unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
COMPUTER = (SRC / "computer-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_t3_lead_suggestions_and_assign_prompt():
    # lead starters lead-shaped; no-Space lead gets assign prompt chip
    assert "汇报本空间成员的状态" in INDEX
    assert "给负责人指派空间" in INDEX
    # assign chip is a real entry (create-Space), not a chat message
    assert 't==="给负责人指派空间"' in INDEX
    # CEO/member starters unchanged
    assert '"汇报全部空间的情况","看各空间待批准的事"' in INDEX
    assert '"汇报我手头工作的进度"' in INDEX  # member chips: T4 shape
    for zh in ("汇报本空间成员的状态", "给负责人指派空间",
               "负责人工作面"):
        assert zh in EN, zh


def test_t3_lead_rollup_card_member_dispatch():
    assert "leadRollup" in INDEX  # snapshot carries it
    assert "leadRollup" in COMPUTER
    assert "负责人工作面" in COMPUTER
    # no-Space prompt with real create/assign entry in right zone
    assert "还没指派空间" in COMPUTER
    assert 'onAction("lead-space")' in COMPUTER
    # dispatch-to-member prefilled member, not lead itself
    assert 'onAction("lead-dispatch"' in COMPUTER
    assert 'kind==="lead-dispatch"' in INDEX
    assert "jcOpenDispatch({employeeId:arg" in INDEX
    # honest task roll-up, no invented numbers unconnected
    assert "连接后端后显示本空间任务汇总" in COMPUTER


def test_t3_create_space_assigns_members():
    # selecting members at Space creation writes companyId so the
    # lead prompt disappears after assignment (both live/local paths
    # share the assign helper)
    assert "assignSpaceMembers" in INDEX
    assert "e.companyId=c.id" in INDEX
