import sqlite3
import pytest
from src.workbench.store import WorkbenchStore

@pytest.fixture()
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "w.db"))

def test_bare_principals_not_split(store):
    c = store.create_group_chat("a", "team", ["bot1"])
    assert store.list_group_chats("alice") == []
    assert store.get_group_chat("alice", c["id"]) is None
    assert store.delete_group_chat("bob", c["id"]) is False
    assert [x["id"] for x in store.list_group_chats(["a"])] == [c["id"]]
    assert store.list_group_chats([]) == []
    assert store.list_group_chats({"a": 1}) == []

def test_create_shapes(store):
    for owner, name, members in [
        ({"api_key": "SECRET"}, "n", ["b"]), ("a", {"t": "SECRET"}, ["b"]),
        ("a", "n", "botX"), ("a", "x" * 5000, ["b"]), ("a", "n\nline", ["b"]),
        ("a", "n", [""]), ("a", "n", [{"k": "SECRET"}]), ("role:admin", "n", ["b"]),
        ("a", "n", ["b"] * 2000),
    ]:
        with pytest.raises(ValueError):
            store.create_group_chat(owner, name, members)
    assert store.list_group_chats(["a"]) == []

def test_update_flags_and_name(store):
    c = store.create_group_chat("a", "team", ["bot1"])
    r = store.update_group_chat(["a"], c["id"], {"archived": "false", "left": 1})
    assert r["archived"] is False and r["left"] is False
    r = store.update_group_chat(["a"], c["id"], {"archived": True, "name": {"t": "SECRET"}})
    assert r["archived"] is False and r["name"] == "team"
    assert store.update_group_chat(["a"], c["id"], "archived")["name"] == "team"
    assert store.update_group_chat(["a"], c["id"], {"archived": True})["archived"] is True

def test_member_and_id_shapes(store):
    c = store.create_group_chat("a", "team", ["bot1"])
    assert store.add_group_chat_member(["a"], c["id"], {"k": "SECRET"})["member_bot_ids"] == ["bot1"]
    assert store.add_group_chat_member(["a"], c["id"], "bot2")["member_bot_ids"] == ["bot1", "bot2"]
    assert store.get_group_chat(["a"], {"k": "SECRET"}) is None
    assert store.remove_group_chat_member(["a"], c["id"], {"k": 1})["member_bot_ids"] == ["bot1", "bot2"]

def test_tampered_row_read_clean(store, tmp_path):
    c = store.create_group_chat("a", "team", ["bot1"])
    conn = sqlite3.connect(str(tmp_path / "w.db"))
    conn.execute("update group_chats set archived='false',left_group='false',name=? where id=?",
                 ("y" * 5000 + "\nSECRET", c["id"]))
    conn.execute("insert into group_chat_members values (?,?,?)", (c["id"], "z" * 5000, "t"))
    conn.commit(); conn.close()
    r = store.get_group_chat(["a"], c["id"])
    assert r["archived"] is False and r["left"] is False
    assert "SECRET" not in r["name"] and len(r["name"]) <= 64
    assert r["member_bot_ids"] == ["bot1"]

def test_gateway_models_and_space_ok():
    from src.gateway.workbench import GroupChatCreateRequest, _group_chat_space_ok
    with pytest.raises(Exception):
        GroupChatCreateRequest(name="n", member_bot_ids=["b"] * 2000)
    with pytest.raises(Exception):
        GroupChatCreateRequest(name="n", member_bot_ids=["x" * 500])
    class Ctx: principal = "alice"; is_root = False; subtree = []
    # bare-string members must not split into single-char bot ids
    assert _group_chat_space_ok(Ctx(), {"owner": {"k": "SECRET"}, "member_bot_ids": "bot1"}) is True
    assert _group_chat_space_ok(Ctx(), "garbage") is False
