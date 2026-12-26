"""Fix batch T1 guards (three-bot 5,7,9,12,13 + botchat 1).

5 lead profile department: members only, lead shows 无部门 like CEO;
7+12 chat header: reporting line per role, never empty-field double dot;
9 roster member indented under its lead;
13 default avatar next unused (verify create island + bridge).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
PROFILE = (SRC / "profile-island.tsx").read_text(encoding="utf-8")
ISLANDS = (SRC / "islands.tsx").read_text(encoding="utf-8")
CREATE = (SRC / "create-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_t1_lead_profile_no_department():
    # dept row: chief and lead both 无部门, only member 未分部门
    assert PROFILE.count('isChief || isLead ? "无部门"') == 2


def test_t1_chat_header_reporting_no_double_dot():
    # header built from non-empty parts incl. reporting line
    assert "chatHeadParts" in INDEX
    assert '"向" + bossName(e) + "汇报"' in INDEX
    assert "${e.role} · ${e.dept} ·" not in INDEX
    assert EN["向{{v1}}汇报"] == "Reports to {{v1}}"


def test_t1_roster_member_indented():
    assert "indent" in ISLANDS
    assert "bot-indent" in ISLANDS
    assert ".bot-indent{" in INDEX
    assert "indent:" in INDEX  # islandEmp snapshot carries it


def test_t1_default_avatar_next_unused():
    assert "usedAvatarIds" in CREATE
    assert "!(bridge.usedAvatarIds ?? []).includes(a.id)" in CREATE
    assert "usedAvatarIds:state.employees" in INDEX
