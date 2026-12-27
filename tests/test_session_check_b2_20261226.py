"""Session residual faces guard (session-check-b续 2026-12-26).

ACP external-agent sessions, per-bot browser sessions and chat
session registration previously str()-ified / crashed on garbage
identity: a list bot id became the repr session "['bot1']", a
falsy non-string space silently dropped browser isolation, a
list ACP session id crashed unhashable, and a list chat session
id registered the repr key "jarvis-['s1']".
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ON = {"JARVIS_ACP_ENABLED": "1"}


def test_acp_session_identity_and_registry_garbage():
    from src.ai.tools.acp_driver import (
        AcpSession, DriverDescriptor, acp_enabled,
        builtin_registry, decode_frame, encode_frame)

    r = builtin_registry()
    # Explicit empty env must not fall back to os.environ.
    assert acp_enabled({}) is False
    assert acp_enabled({"JARVIS_ACP_ENABLED": ["1"]}) is False
    assert acp_enabled("garbage") is False
    # Garbage identity refuses, never crashes / repr-stores.
    assert r.open_session("jcode", ["s1"], "sp1", env=ON) is None
    assert r.open_session("jcode", "s2", ["sp1"], env=ON) is None
    assert r.open_session("jcode", "  ", "sp1", env=ON) is None
    assert r.open_session("jcode", "s\n3", "sp1", env=ON) is None
    assert r.open_session(["jcode"], "s4", "sp1", env=ON) is None
    assert r.get_session(["s"], "sp1") is None
    assert r.get_session("s", ["sp1"]) is None
    assert r.driver_status(["jcode"]) == "unavailable"
    assert r.approval_category("jcode", ["prompt"]) is None
    # Bare-string self-report is ONE capability, not characters;
    # garbage items clean away instead of crashing unhashable.
    assert r.effective_capabilities("jcode", "prompt") == \
        frozenset({"prompt"})
    assert r.effective_capabilities(
        "jcode", [["prompt"], "prompt", 3]) == frozenset({"prompt"})
    # Descriptor direct construction is judged the same way.
    with pytest.raises(ValueError):
        DriverDescriptor(["x"], ("x",), frozenset())
    with pytest.raises(ValueError):
        DriverDescriptor("x2", "rm -rf", frozenset())
    with pytest.raises(ValueError):
        DriverDescriptor("x3", ("x",), frozenset({"bogus"}))
    d = DriverDescriptor("x4", ["x", "--flag"], "prompt")
    assert d.command == ("x", "--flag")
    assert d.registered_capabilities == frozenset({"prompt"})
    with pytest.raises(ValueError):
        r.register("not-a-descriptor")
    # Direct session construction judged; state/spent garbage refuse.
    with pytest.raises(ValueError):
        AcpSession(["s"], "jcode", "sp1")
    with pytest.raises(ValueError):
        AcpSession("s", "jcode", "sp1", state="banana")
    with pytest.raises(ValueError):
        AcpSession("s", "jcode", "sp1", spent_usd=float("nan"))
    # Reap garbage never kills / crashes.
    s = r.open_session("jcode", "keep", "sp1", env=ON)
    assert s is not None
    assert r.reap_idle(float("nan")) == []
    assert r.reap_idle("60") == []
    assert r.reap_idle(-1) == []
    assert r.get_session("keep", "sp1") is s
    # Frame codec garbage.
    assert decode_frame(["x"]) is None
    assert decode_frame(b"x" * 2_000_000) is None
    with pytest.raises(ValueError):
        encode_frame(["x"])
    with pytest.raises(ValueError):
        encode_frame({1: "x"})


def test_browser_bot_session_identity_and_isolation():
    from src.ai.tools.browser_tools import (
        BrowserError, _bot_session_key, bot_session_state,
        close_bot_session)

    with pytest.raises(BrowserError):
        _bot_session_key(["bot1"])
    with pytest.raises(BrowserError):
        _bot_session_key("bot\n1")
    with pytest.raises(BrowserError):
        _bot_session_key("bot1", ["sp1"])
    # Falsy non-string space must not silently drop isolation.
    with pytest.raises(BrowserError):
        _bot_session_key("bot1", 0)
    with pytest.raises(BrowserError):
        bot_session_state(["bot1"])
    with pytest.raises(BrowserError):
        close_bot_session("bot1", space_id=False)
    assert _bot_session_key("bot1") == "bot1"
    assert _bot_session_key("bot1", "") == "bot1"
    assert _bot_session_key("bot1", None) == "bot1"
    assert _bot_session_key("bot1", "sp1") != \
        _bot_session_key("bot1", "sp2")


def test_chat_session_registration_identity(tmp_path):
    from src.ai.conversation_store import (
        ConversationStore, ConversationStoreError)

    store = ConversationStore(str(tmp_path / "conv.db"))
    for bad in (["s1"], "s\n1", "", "  ", 123, None, "jarvis-["):
        with pytest.raises(ConversationStoreError):
            store.register_chat_session(bad)
    with pytest.raises(ConversationStoreError):
        store.register_chat_session("ok-1", agent_id=["bot1"])
    with pytest.raises(ConversationStoreError):
        store.register_chat_session("ok-1", space_id=["sp1"])
    with pytest.raises(ConversationStoreError):
        store.register_chat_session("ok-1", parent_session_id=["p1"])
    with pytest.raises(ConversationStoreError):
        store.register_chat_session("ok-1", title=["t"])
    row = store.register_chat_session(
        "workbench-bot-a", agent_id="bot-a", space_id="sp1",
        title="hello", source="gateway")
    assert row["session_id"].endswith("workbench-bot-a")
    # Read faces clean garbage to no-match, never repr-match/crash.
    assert store.get_chat_session(["workbench-bot-a"]) is None
    assert store.get_chat_session("workbench\nbot-a") is None
    assert store.session_lifecycle_statuses("workbench-bot-a") == {}
    assert store.session_lifecycle_statuses(
        [["x"], row["session_id"]]) == {
            row["session_id"]: row["lifecycle_status"]}
    # Archived flag: "false" must not archive.
    out = store.set_chat_session_archived(
        row["session_id"], "false")
    assert out["archived"] in (0, False)
