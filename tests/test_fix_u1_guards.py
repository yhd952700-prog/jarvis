"""Fix batch U1 guards (botchat 4,5,10,11,12,13).

4 attach + gives visible feedback while unconnected, one pattern
  with mic (honest label before the picker, toast after choosing);
5 quick actions stay reachable after the first send (compact row,
  welcome card only on an empty chat);
10 right-zone tasks expand this Bot's own list in place instead of
  jumping to the task-page registry;
11 evidence card in plain words (no trust-tier/excerpt jargon on
  the owner surface, unconnected state one honest line);
12 print dialog never claims backend data while unconnected;
13 split-compare gated before opening when fewer than 2 employees
  (top-right key and bot menu both disabled with reason).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
ISLANDS = (SRC / "islands.tsx").read_text(encoding="utf-8")
COMPOSER = (SRC / "composer-island.tsx").read_text(encoding="utf-8")
CARDS = (SRC / "cards-island.tsx").read_text(encoding="utf-8")
EVIDENCE = (SRC / "evidence-island.tsx").read_text(encoding="utf-8")
MENUS = (SRC / "menus-island.tsx").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_u1_attach_feedback():
    assert "onAttachClick" in COMPOSER
    assert "选好后显示在输入框上方" in COMPOSER
    assert "onAttachClick" in HOST
    assert "可以先选文件" in HOST
    assert "选好后显示在输入框上方，随下一条消息发送" in EN


def test_u1_quick_actions_after_first_send():
    # host no longer withdraws suggestions after the first message
    assert "(state.chats[sel]||[]).length>1)return []" not in HOST
    # island: welcome card only when empty, compact quick row after
    assert "quick-actions" in ISLANDS
    assert "快捷" in ISLANDS
    assert "快捷" in EN


def test_u1_all_tasks_stays_with_this_bot():
    assert 'bridge.onAct("bcAllTasks")' not in CARDS
    assert "展开这位员工的全部任务" in CARDS
    assert "展开这位员工的全部任务" in EN


def test_u1_evidence_plain_words():
    assert "可信分档" not in EVIDENCE
    assert "原文摘录" not in EVIDENCE
    assert "每条结论从哪来" in EVIDENCE
    assert "每条结论从哪来" in EN


def test_u1_print_never_claims_backend_data_unconnected():
    # subtitle branches on live(), like the compare print already did
    assert 'e.role+"（后端真数据）"' not in HOST
    assert "还没连接后端，无真数据" in HOST


def test_u1_split_compare_gated_before_opening():
    assert "employeeCount" in MENUS
    assert "至少要有两位员工才能分屏对比" in MENUS
    assert "employeeCount" in HOST
    # top-right key disabled with reason below two employees
    assert "bc.disabled" in HOST
    assert "至少要有两位员工才能分屏对比，先创建第二位员工" in EN
