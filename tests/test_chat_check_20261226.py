"""Chat check 2026-12-26: chat message judgement surfaces.

登记: docs/CHAT-CHECK-20261226.md
"""
from __future__ import annotations

import pytest


def _store(tmp_path):
    from src.ai.conversation_store import ConversationStore
    return ConversationStore(str(tmp_path / "chat.db"))


def test_chat_value_authority():
    from src.common.chat_value import (
        chat_content_or_none, chat_role_or_none, chat_status_or_none,
        chat_turn_or_none)

    assert chat_role_or_none(" user ") == "user"
    assert chat_role_or_none("ASSISTANT") == "assistant"
    for bad in ("system", "tool", "", None, ["user"], 1, True):
        assert chat_role_or_none(bad) is None, repr(bad)
    assert chat_status_or_none(None) == "completed"
    assert chat_status_or_none(" pending ") == "pending"
    for bad in ("weird", "completed\nx", ["completed"], 1):
        assert chat_status_or_none(bad) is None, repr(bad)
    assert chat_turn_or_none(1) == 1
    for bad in (0, -1, True, 1.5, "1", None, 10 ** 12):
        assert chat_turn_or_none(bad) is None, repr(bad)
    assert chat_content_or_none("line1\r\nline2") == "line1\nline2"
    assert chat_content_or_none("") == ""
    for bad in (["hi"], 123, None, "a\x00b", "a\ud800b",
                "a\u202eb", "x" * 100001):
        assert chat_content_or_none(bad) is None, repr(bad)[:40]


def test_append_rejects_system_role_and_garbage(tmp_path):
    from src.ai.conversation_store import ConversationStoreError
    store = _store(tmp_path)
    store.append("p1", 1, "user", "hello")
    for args in (("p1", 2, "system", "INJECTED"),
                 ("p1", 2, "tool", "INJECTED"),
                 ("p1", 2, "user", ["hi"]),
                 ("p1", True, "user", "x"),
                 ("p1", -1, "user", "x"),
                 ("p1", 2, "user", "a\x00b"),
                 ("p1", 2, "user", "x" * 100001),
                 (["p1"], 2, "user", "x"),
                 ("", 2, "user", "x")):
        with pytest.raises(ConversationStoreError):
            store.append(*args)
    with pytest.raises(ConversationStoreError):
        store.append("p1", 2, "assistant", "x", status="weird\nstatus")
    with pytest.raises(ConversationStoreError):
        store.append_turn("p1", 2, "q", ["a"])
    with pytest.raises(ConversationStoreError):
        store.presave_user_turn("p1", ["hi"], client_request_id=["k"])
    assert [r["role"] for r in store.load("p1")] == ["user"]


def test_load_limits_and_stored_bad_rows(tmp_path):
    store = _store(tmp_path)
    store.append_turn("p1", 1, "q", "a")
    assert len(store.load("p1", limit=-1)) == 0
    assert len(store.load("p1", limit="x")) == 0
    assert len(store.load_recent("p1", -1)) == 0
    assert len(store.load_recent("p1", "x")) == 0
    # 存量坏行：blob 正文/垃圾 turn/垃圾时间/未知 role 不崩、不喂模型
    store._conn.execute(
        "INSERT INTO conversation_turns (principal_id, turn, role,"
        " content, owner_principal, status, attachments, created_at)"
        " VALUES ('p1', 'x', 'system', x'00ff', '', 'weird', '[]',"
        " 'garbage')")
    store._conn.commit()
    rows = store.load("p1")
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert all(isinstance(r["content"], str) for r in rows)
    turns = store.load_turns("p1")
    assert turns[-1]["role"] == "system"  # 导出如实，不冒充
    assert turns[-1]["turn"] == 0
    assert turns[-1]["content"] == ""
    assert turns[-1]["created_at"] == 0
    assert turns[-1]["status"] == "completed"
    page = store.load_page("p1", limit=10)
    assert page["history"][-1]["content"] == ""


def test_shared_thread_rejects_repr_and_controls(tmp_path):
    from src.ai.conversation_store import ConversationStoreError
    store = _store(tmp_path)
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread(["t"], ["BotA"], owner="human:x")
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("t", [["BotA"]], owner="human:x")
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("t\nx", ["BotA"], owner="human:x")
    thread = store.create_shared_thread("t", ["BotA"], owner="human:x")
    for bad in (["hi"], "a\x00b", "a\ud800b"):
        with pytest.raises(ConversationStoreError):
            store.append_shared_message(
                thread["thread_id"], "BotA", bad,
                principals=["human:x"])
    with pytest.raises(ConversationStoreError):
        store.append_shared_message(
            thread["thread_id"], ["BotA"], "hi",
            principals=["human:x"])
    ok = store.append_shared_message(
        thread["thread_id"], "BotA", "hi", principals=["human:x"])
    assert ok["content"] == "hi"
