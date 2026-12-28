"""Thread check b 2026-12-27: shared-thread owner/id/epoch residual.

Probes (temp dirs only) proved: create stored/returned garbage
owners verbatim (role:admin, secret-shaped, newline, 5000 chars,
bidi) and a secret-shaped owner was listable by that secret;
a stored human:alice thread was get-visible to alice but missing
from her list; spaced/garbage thread_ids listed as phantom rows
(empty id, zero count) that get could never reach; text/blob/
far-future created_at pinned list order ahead of real rows; and
stats echoed role:/secret-shaped principal keys.
"""
import os

import pytest

from src.ai.conversation_store import ConversationStore
from src.common.chat_value import chat_principal_or_none, stored_epoch

SECRET = "sk-" + "A" * 40


@pytest.fixture()
def store(tmp_path):
    return ConversationStore(os.path.join(str(tmp_path), "c.db"))


def _insert(store, rows):
    store._conn.executemany(
        "INSERT INTO shared_threads "
        "(thread_id,title,participants,active_bot,owner,created_at,"
        "updated_at) VALUES (?,?,?,?,?,?,?)", rows)
    store._conn.commit()


def test_create_owner_judged_or_unassigned(store):
    for owner in ("role:admin", SECRET, "alice\nSECRET", "x" * 5000,
                  "alice\u202eadmin"):
        thread = store.create_shared_thread("t", ["BotA"], owner=owner)
        assert thread["owner"] == "__unassigned__"
        assert SECRET not in str(thread)
    assert store.list_shared_threads([SECRET]) == []
    folded = store.create_shared_thread(
        "t", ["BotA"], owner="human:human:alice")
    assert folded["owner"] == "alice"
    assert [t["thread_id"] for t in store.list_shared_threads(["alice"])] \
        == [folded["thread_id"]]


def test_stored_owner_list_get_consistent_and_judged(store):
    _insert(store, [
        ("shared-human0000001", "h", '["BotA"]', "BotA",
         "human:alice", 1001, 1001),
        ("shared-secret000001", "s", '["BotA"]', "BotA",
         SECRET, 1002, 1002),
        ("shared-role00000001", "r", '["BotA"]', "BotA",
         "role:admin", 1003, 1003),
        (" shared-spaced0001 ", "sp", '["BotA"]', "BotA",
         "alice", 1004, 1004),
        ("bad\nid", "bad", '["BotA"]', "BotA", "alice", 1005, 1005),
    ])
    listed = store.list_shared_threads(["alice"])
    assert [t["thread_id"] for t in listed] == ["shared-human0000001"]
    assert listed[0]["owner"] == "alice"
    assert store.get_shared_thread(
        "shared-human0000001", ["alice"])["owner"] == "alice"
    assert store.list_shared_threads([SECRET]) == []
    assert store.list_shared_threads(["role:admin"]) == []


def test_garbage_created_at_never_pins_list_order(store):
    _insert(store, [
        ("shared-real00000001", "real", '["BotA"]', "BotA",
         "alice", 2000, 2000),
        ("shared-textgarbage1", "tg", '["BotA"]', "BotA",
         "alice", "zzz-garbage", 2000),
        ("shared-blobtime0001", "blob", '["BotA"]', "BotA",
         "alice", b"\xff\xfe", 2000),
        ("shared-future000001", "future", '["BotA"]', "BotA",
         "alice", 99999999999, 2000),
    ])
    listed = store.list_shared_threads(["alice"])
    assert listed[0]["thread_id"] == "shared-real00000001"
    assert all(t["created_at"] <= 4102444800 for t in listed)
    assert stored_epoch(99999999999) == 0.0
    assert stored_epoch(2000) == 2000.0


def test_stats_and_principal_secret_role_dropped(store):
    store._conn.executemany(
        "INSERT INTO conversation_turns "
        "(principal_id, turn, role, content) VALUES (?,?,?,?)",
        [(SECRET, 1, "user", "x"), ("role:admin", 1, "user", "x"),
         ("alice", 1, "user", "x")])
    store._conn.commit()
    assert store.stats()["principals"] == {"alice": 1}
    assert chat_principal_or_none(SECRET) is None
    assert chat_principal_or_none("role:admin") is None
    assert chat_principal_or_none("jarvis-alice-s1") == "jarvis-alice-s1"


def test_canonicalize_owner_bounded_and_folds(store):
    _insert(store, [
        ("shared-canon0000001", "c", '["BotA"]', "BotA",
         "human:bob", 1000, 1000),
        ("shared-canon0000002", "c", '["BotA"]', "BotA",
         "human:" + "x" * 5000, 1000, 1000),
    ])
    store._canonicalize_owner_columns()
    owners = dict(store._conn.execute(
        "SELECT thread_id, owner FROM shared_threads").fetchall())
    assert owners["shared-canon0000001"] == "bob"
    assert len(owners["shared-canon0000002"]) > 5000  # garbage untouched
    assert [t["thread_id"] for t in store.list_shared_threads(["bob"])] \
        == ["shared-canon0000001"]
