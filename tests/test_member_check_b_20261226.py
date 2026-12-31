"""member-check-b 2026-12-26: membership shape judgement guards."""
import sqlite3
import threading

import pytest

from src.company_space.store import CompanySpaceStore, IsolationError


@pytest.fixture()
def store(tmp_path):
    s = CompanySpaceStore(tmp_path / "cs.db")
    yield s
    s.close()


def _raw(store, rows):
    conn = sqlite3.connect(store.db_path)
    # Simulate a pre-CHECK legacy table for role garbage.
    conn.execute("ALTER TABLE space_memberships RENAME TO m_old")
    conn.execute(
        "CREATE TABLE space_memberships(space_id TEXT,principal_id TEXT,"
        "role TEXT,created_at REAL,PRIMARY KEY(space_id,principal_id))")
    conn.execute("INSERT INTO space_memberships SELECT * FROM m_old")
    conn.execute("DROP TABLE m_old")
    for row in rows:
        conn.execute("INSERT INTO space_memberships VALUES(?,?,?,?)", row)
    conn.commit()
    conn.close()


def test_bad_space_and_actor_shapes_do_not_crash(store):
    a = store.create_company("Acme", "alice")
    sid = a["space_id"]
    assert store.get_membership(["x"], "alice") is None
    assert store.list_members(["x"]) == []
    assert store.list_members(None) == []
    with pytest.raises(LookupError):
        store.add_member(["x"], "bob")
    with pytest.raises(IsolationError):
        store.add_member(sid, "bob", actor=["alice"])
    with pytest.raises(IsolationError):
        store.add_member(sid, "bob", actor="role:admin")
    assert store.remove_member(["x"], "alice") is False
    with pytest.raises(LookupError):
        store.set_member_role(sid, ["alice"], "member")
    # Bare-string required_roles is ONE role, not its characters.
    ctx = store.resolve_space_context(sid, "alice", required_roles="owner")
    assert ctx.role == "owner"
    with pytest.raises(IsolationError):
        store.resolve_space_context(sid, "alice", required_roles="superuser")
    with pytest.raises(IsolationError):
        store.resolve_space_context(sid, "alice", required_roles=[["owner"]])


def test_legacy_bad_rows_fail_closed_not_promoted(store):
    a = store.create_company("Acme", "alice")
    sid = a["space_id"]
    _raw(store, [
        (sid, " human:bob ", "member", 1.0),
        (sid, "mallory", "OWNER", 1.0),
        (sid, "eve", "superuser", 1.0),
        (sid, "role:admin", "admin", 1.0),
        (sid, "dave", "member", "garbage"),
        (sid, "erin", "member", float("inf")),
    ])
    members = {m["principal_id"]: m for m in store.list_members(sid)}
    assert set(members) == {"alice", "dave", "erin"}
    assert members["dave"]["created_at"] == 0.0
    assert members["erin"]["created_at"] == 0.0
    assert store.get_membership(sid, "bob") is None
    assert store.list_memberships("bob") == []
    for who in ("bob", "mallory", "eve", "role:admin"):
        with pytest.raises(IsolationError):
            store.resolve_space_context(sid, who)
        with pytest.raises(IsolationError):
            store.add_member(sid, "newguy", actor=who)
    # Canonical bob can still be added; shadow row never merges.
    store.add_member(sid, "bob", actor="alice")
    assert store.get_membership(sid, "human:bob")["role"] == "member"


def test_owners_bare_string_is_one_principal(store):
    a = store.create_company("Acme", "a")
    sid = a["space_id"]
    # 'alice' must not match member 'a' character by character.
    assert store.get_space(sid, "alice") is None
    assert store.get_space(sid, "a") is not None
    assert [s["space_id"] for s in store.list_spaces("a")] == [sid]
    assert store.list_spaces("alice") == []
    assert store.list_spaces([["a"], None, " a "])[0]["space_id"] == sid


def test_last_owner_race_cannot_orphan_space(store):
    a = store.create_company("Acme", "alice")
    sid = a["space_id"]
    store.add_member(sid, "bob", "owner", actor="alice")
    results = []

    def demote(who, actor):
        try:
            store.set_member_role(sid, who, "member", actor=actor)
            results.append("ok")
        except IsolationError:
            results.append("refused")

    threads = [threading.Thread(target=demote, args=("alice", "bob")),
               threading.Thread(target=demote, args=("bob", "alice"))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    owners = [m for m in store.list_members(sid) if m["role"] == "owner"]
    assert len(owners) == 1
    assert sorted(results) == ["ok", "refused"]


def test_member_value_authority():
    from src.common.member_value import (
        member_row_out, member_space_id_or_none, required_roles_or_none)
    assert member_space_id_or_none(" sp-1 ") == "sp-1"
    assert member_space_id_or_none(["sp-1"]) is None
    assert member_space_id_or_none("sp 1") is None
    assert required_roles_or_none(None) is None
    assert required_roles_or_none(" Owner ") == ("owner",)
    assert required_roles_or_none("superuser") == ()
    assert required_roles_or_none([["owner"]]) == ()
    assert member_row_out({"space_id": "sp-1", "principal_id": "alice",
                           "role": "owner", "created_at": 5})["role"] == "owner"
    assert member_row_out({"space_id": "sp-1", "principal_id": "alice",
                           "role": "OWNER", "created_at": 5}) is None
    assert member_row_out("garbage") is None
