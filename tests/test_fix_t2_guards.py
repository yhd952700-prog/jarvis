"""Fix batch T2 guards (three-bot 1,2,3 CEO roll-up).

1 CEO suggestions CEO-shaped (all-Space overview, approvals across
  Spaces, lead status), distinct from lead/member starters;
2 CEO right zone roll-up card (Spaces/leads/members/pending) from
  real roster data, honest unconnected note, lead/member unchanged;
3 conclusion-evidence presence rule identical all roles: evidence
  box survives results-zone re-render (sibling anchor, not wiped).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
COMPUTER = (SRC / "computer-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_t2_ceo_suggestions_distinct():
    assert "汇报全部空间的情况" in INDEX
    assert "看各空间待批准的事" in INDEX
    assert "汇报各空间负责人的状态" in INDEX
    # CEO approval chip is a real entry like the generic one
    assert 't==="看各空间待批准的事"' in INDEX
    # generic starters remain for lead/member
    assert '"汇报我手头工作的进度"' in INDEX  # member chips: T4 shape
    for zh in ("汇报全部空间的情况", "看各空间待批准的事",
               "汇报各空间负责人的状态", "全空间总览"):
        assert zh in EN, zh


def test_t2_ceo_rollup_card_real_counts():
    assert "ceoRollup" in INDEX  # snapshot carries it
    assert "state.companies" in INDEX
    assert "ceoRollup" in COMPUTER
    assert "全空间总览" in COMPUTER
    # honest unconnected note, no fake pending claim
    assert "连接后端后显示各空间待批准" in COMPUTER


def test_t2_evidence_presence_all_roles():
    # evidence box anchored after results zone, not inside the
    # React-owned zone that re-renders wipe per role/timing
    assert "zone.after(box)" in INDEX
    assert "zone.appendChild(box)" not in INDEX
