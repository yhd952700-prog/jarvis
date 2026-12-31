"""Fix batch T5 guards (three-bot 14,15,16 + botchat 2,3,6,7,8,9).

14/2 toolbar vs welcome dedup: session history lives only in the
  chat toolbar, welcome keeps tasks/results entries only;
3 empty chat: search/export disabled with reason before the first
  message, shared states its unconnected reason;
15/6/9 one global unconnected state (fix J) and the created toast
  no longer sits over the chat header;
16/7 right six keys each carry a per-key reason while unconnected;
8 team computer tab states its all-members scope.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
ISLANDS = (SRC / "islands.tsx").read_text(encoding="utf-8")
SESSION = (SRC / "session-island.tsx").read_text(encoding="utf-8")
COMPUTER = (SRC / "computer-island.tsx").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_t5_welcome_toolbar_dedup():
    # welcome no longer duplicates the toolbar session entry
    assert 'onWorkEntry?.("sessions")' not in ISLANDS
    assert 'onWorkEntry?.("tasks")' in ISLANDS
    assert 'onWorkEntry?.("results")' in ISLANDS
    # toolbar remains the single session/search/export entry
    assert "onSessions" in SESSION and "onSearch" in SESSION
    assert "repeat(2,1fr)" in HOST  # two welcome entries, no gap slot


def test_t5_empty_chat_tools_reason():
    assert "hasMessages" in SESSION
    assert "还没有消息，先发第一条" in SESSION
    assert "disabled={!st.hasMessages}" in SESSION
    # host feeds real message count and re-renders on renderAll
    assert "hasMessages" in HOST
    assert "jcMountTools" in HOST
    for zh in ("还没有消息，先发第一条再搜索", "还没有消息，先发第一条再导出"):
        assert zh in EN, zh


def test_t5_toast_and_six_keys_and_team_scope():
    # toast sits below the top bar, not over the chat header subtitle
    assert ".toast{position:fixed;left:50%;top:calc(var(--ctl-lg)" in HOST
    # six keys carry per-key unconnected reasons
    assert "连接后端后才能停止任务" in HOST
    assert "连接后端后才能接管" in HOST
    # team tab states all-members scope
    assert "全员电脑状态" in COMPUTER
    assert "全员电脑状态" in EN
