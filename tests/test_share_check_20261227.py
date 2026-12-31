"""Share-check 2026-12-27: shared-thread shapes fail closed."""
import json

import pytest

from src.ai.conversation_store import ConversationStore, ConversationStoreError
from src.gateway import shared_threads as st


@pytest.fixture()
def store(tmp_path):
    return ConversationStore(str(tmp_path / "c.db"))


def test_include_unassigned_only_true(store):
    old = store.create_shared_thread("old", ["botA"], owner="")
    for inc in ("false", 1, ["x"], {"a": 1}):
        assert store.list_shared_threads(["bob"], include_unassigned=inc) == []
        with pytest.raises(ConversationStoreError):
            store.get_shared_thread(old["thread_id"], ["bob"],
                                    include_unassigned=inc)
    assert [t["title"] for t in store.list_shared_threads(
        ["bob"], include_unassigned=True)] == ["old"]


def test_principals_bare_string_and_dict_do_not_split(store):
    store.create_shared_thread("one", ["botA"], owner="a")
    store.create_shared_thread("hi", ["botA"], owner="alice")
    assert [t["title"] for t in store.list_shared_threads("alice")] == ["hi"]
    assert store.list_shared_threads({"alice": 1}) == []
    assert store.list_shared_threads([["alice"], None, 123]) == []
    assert [t["title"] for t in store.list_shared_threads(
        ["human:alice"])] == ["hi"]


def test_tampered_row_cleaned(store):
    t = store.create_shared_thread("hi", ["botA", "botB"], owner="alice")
    store._conn.execute(
        "UPDATE shared_threads SET title=?, participants=?, active_bot=? "
        "WHERE thread_id=?",
        ("T\nFORGED " + "x" * 5000,
         json.dumps(["botA", "evil\nname", "y" * 5000, "botA"]
                    + ["p%d" % i for i in range(100)]),
         "ghost\nFORGED " + "z" * 5000, t["thread_id"]))
    store._conn.execute(
        "INSERT INTO shared_thread_messages"
        "(thread_id,bot_name,role,kind,content) VALUES(?,?,?,?,?)",
        (t["thread_id"], "botA\nX", "weird", "evil", "c" * 100000))
    store._conn.commit()
    v = store.get_shared_thread(t["thread_id"], ["alice"])
    assert "\n" not in v["title"] and len(v["title"]) <= 200
    assert len(v["participants"]) <= 20
    assert all("\n" not in p and len(p) <= 120 for p in v["participants"])
    assert v["active_bot"] in v["participants"] or v["active_bot"] == ""
    msg = v["messages"][-1]
    assert len(msg["content"]) <= 8000
    assert msg["kind"] in ("message", "event")
    assert msg["role"] in ("bot", "event", "user", "assistant", "")
    assert "\n" not in msg["bot_name"]


def test_thread_id_garbage_neutral_error(store):
    for tid in (["secret"], "x" * 5000 + "\nFORGED", None, 123):
        with pytest.raises(ConversationStoreError) as exc:
            store.get_shared_thread(tid, ["alice"])
        assert "secret" not in str(exc.value)
        assert len(str(exc.value)) < 200
        assert "\n" not in str(exc.value)


def test_create_dict_participants_rejected(store):
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("d", {"botA": 1}, owner="alice")
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("d", "botA", owner="alice")


def test_participants_space_gate_bare_string_not_split(monkeypatch):
    # Bare string is ONE participant, never its characters (chars are
    # unbound names and would bypass a space-bound participant gate).
    seen = []
    import src.gateway.space_guard as sg
    monkeypatch.setattr(sg, "agent_name_space_member_ok",
                        lambda pr, name, is_root=False: seen.append(name) or True)
    monkeypatch.setattr(sg, "principal_is_root", lambda pr: False)
    assert st._participants_space_ok("alice", "boundBot", False) is True
    assert seen == ["boundBot"]
    assert st._participants_space_ok("alice", {"botA": 1}, False) is False
    assert st._participants_space_ok("alice", [["botA"]], False) is False
    assert st._participants_space_ok("alice", None, False) is True
