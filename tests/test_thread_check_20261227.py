"""Thread check 2026-12-27: shared-thread residual faces fail closed.

Probes (temp dirs only) proved: evil str subclasses crashed
create/append/handoff/get with secret-bearing errors, stored
message kind/role __eq__ hooks ran, the router echoed raw
unbounded thread_id in 404s, create accepted 100k bot_names,
list returned unbounded threads (N+1 counts), and stats echoed
unbounded garbage principal keys verbatim.
"""
import os

import pytest

from src.ai.conversation_store import ConversationStore, ConversationStoreError
from src.common.chat_value import stored_shared_message
from src.gateway.shared_threads import (
    SharedThreadCreateRequest,
    _not_found,
)


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("SECRET-LEAK")


class EvilEq(str):
    def __eq__(self, other):
        raise RuntimeError("SECRET-EQ")

    __hash__ = str.__hash__


@pytest.fixture()
def store(tmp_path):
    return ConversationStore(os.path.join(str(tmp_path), "c.db"))


def test_evil_subclass_shapes_refused_neutrally(store):
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread(EvilStr("t"), ["BotA"], owner="alice")
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("t", [EvilStr("BotA")], owner="alice")
    thread = store.create_shared_thread("t", ["BotA", "BotB"], owner="alice")
    tid = thread["thread_id"]
    with pytest.raises(ConversationStoreError):
        store.append_shared_message(tid, EvilStr("BotA"), "hi", ["alice"])
    with pytest.raises(ConversationStoreError):
        store.append_shared_message(tid, "BotA", EvilStr("hi"), ["alice"])
    with pytest.raises(ConversationStoreError):
        store.handoff_shared_thread(tid, EvilStr("BotB"), ["alice"])
    with pytest.raises(ConversationStoreError):
        store.get_shared_thread(EvilStr(tid), ["alice"])
    # Legitimate plain shapes still work end to end.
    msg = store.append_shared_message(tid, "BotA", "hi", ["alice"])
    assert msg["content"] == "hi"
    moved = store.handoff_shared_thread(tid, "BotB", ["alice"])
    assert moved["active_bot"] == "BotB"


def test_stored_message_evil_kind_role_cleaned():
    view = stored_shared_message(
        (1, "BotA", EvilEq("bot"), EvilEq("message"), "hi", 0))
    assert view["role"] == "" and view["kind"] == "message"
    assert view["content"] == "hi"


def test_router_not_found_never_echoes_raw_id():
    detail = _not_found("x\nSECRET" + "y" * 5000).detail
    assert "SECRET" not in detail and "\n" not in detail
    assert len(detail) < 300
    assert "shared-abc" in _not_found("shared-abc").detail


def test_create_request_bot_names_bounded():
    with pytest.raises(Exception):
        SharedThreadCreateRequest(bot_names=["B"] * 1001)
    with pytest.raises(Exception):
        SharedThreadCreateRequest(bot_names=["x" * 121])
    ok = SharedThreadCreateRequest(bot_names=["BotA", "BotB"])
    assert ok.bot_names == ["BotA", "BotB"]


def test_list_shared_threads_bounded(store):
    conn = store._conn
    conn.executemany(
        "INSERT INTO shared_threads "
        "(thread_id,title,participants,active_bot,owner) VALUES (?,?,?,?,?)",
        [(f"shared-{i:016d}", "t", '["BotA"]', "BotA", "alice")
         for i in range(1500)])
    conn.commit()
    assert len(store.list_shared_threads(["alice"])) == 1000


def test_stats_principals_judged_and_bounded(store):
    conn = store._conn
    conn.executemany(
        "INSERT INTO conversation_turns (principal_id, turn, role, content) "
        "VALUES (?,?,?,?)",
        [(f"evil\nSECRET-{i}", 1, "user", "x") for i in range(1500)]
        + [("z" * 5000, 1, "user", "x"), ("alice", 1, "user", "x")])
    conn.commit()
    stats = store.stats()
    assert stats["principals"] == {"alice": 1}
    assert stats["total_turns"] == 1502
