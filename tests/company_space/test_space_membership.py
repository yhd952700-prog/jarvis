"""P0 垂直闭环：space_memberships 权威 + SpaceContext 负测。"""
import sqlite3

import pytest

from src.company_space import CompanySpaceStore, IsolationError, SpaceContext


@pytest.fixture()
def store(tmp_path):
    s = CompanySpaceStore(tmp_path / "cs.db")
    yield s
    s.close()


def test_create_company_auto_owner_membership(store):
    a = store.create_company("公司A", "boss")
    m = store.get_membership(a["space_id"], "boss")
    assert m and m["role"] == "owner" and m["created_at"] > 0
    ctx = store.resolve_space_context(a["space_id"], "boss")
    assert isinstance(ctx, SpaceContext)
    assert ctx.role == "owner" and ctx.company_id == a["company_id"]


def test_cross_space_access_denied(store):
    a = store.create_company("公司A", "boss")
    b = store.create_company("公司B", "other")
    store.add_member(a["space_id"], "alice", "member", actor="boss")
    # alice 是 A 成员，进 B 拒绝；boss 进 B（非成员）同样拒绝。
    with pytest.raises(IsolationError):
        store.resolve_space_context(b["space_id"], "alice")
    with pytest.raises(IsolationError):
        store.resolve_space_context(b["space_id"], "boss")
    with pytest.raises(IsolationError):
        store.resolve_space_context("sp-nope", "boss")
    # 非成员不可见 Space/公司，成员可见。
    assert store.get_space(b["space_id"], ["alice"]) is None
    assert store.get_space(a["space_id"], ["alice"]) is not None
    assert [s["space_id"] for s in store.list_spaces(["alice"])] == [a["space_id"]]


def test_same_user_different_roles_per_space(store):
    a = store.create_company("公司A", "boss")
    b = store.create_company("公司B", "other")
    store.add_member(a["space_id"], "alice", "admin", actor="boss")
    store.add_member(b["space_id"], "alice", "viewer", actor="other")
    assert store.resolve_space_context(a["space_id"], "alice").role == "admin"
    assert store.resolve_space_context(b["space_id"], "alice").role == "viewer"
    # A 的 admin 权不带进 B：B 内要求 admin 拒绝、增删成员拒绝。
    with pytest.raises(IsolationError):
        store.resolve_space_context(b["space_id"], "alice", ("owner", "admin"))
    with pytest.raises(IsolationError):
        store.add_member(b["space_id"], "mallory", "member", actor="alice")
    roles = {m["space_id"]: m["role"] for m in store.list_memberships("alice")}
    assert roles == {a["space_id"]: "admin", b["space_id"]: "viewer"}


def test_duplicate_membership_unique_constraint(store):
    a = store.create_company("公司A", "boss")
    store.add_member(a["space_id"], "alice", "member", actor="boss")
    with pytest.raises(ValueError):
        store.add_member(a["space_id"], "alice", "admin", actor="boss")
    # DB 层 (space_id, principal_id) 唯一约束本身。
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute(
            "INSERT INTO space_memberships VALUES(?,?,?,0)",
            (a["space_id"], "alice", "viewer"))
    store._conn.rollback()
    assert store.get_membership(a["space_id"], "alice")["role"] == "member"


def test_member_crud_and_last_owner_guard(store):
    a = store.create_company("公司A", "boss")
    store.add_member(a["space_id"], "alice", "member", actor="boss")
    assert [m["principal_id"] for m in store.list_members(a["space_id"])] == ["boss", "alice"]
    store.set_member_role(a["space_id"], "alice", "admin", actor="boss")
    assert store.get_membership(a["space_id"], "alice")["role"] == "admin"
    # 普通成员不能增删；最后 owner 不能删/降级。
    store.add_member(a["space_id"], "bob", "member", actor="alice")
    with pytest.raises(IsolationError):
        store.remove_member(a["space_id"], "alice", actor="bob")
    with pytest.raises(IsolationError):
        store.remove_member(a["space_id"], "boss", actor="boss")
    with pytest.raises(IsolationError):
        store.set_member_role(a["space_id"], "boss", "member", actor="boss")
    assert store.remove_member(a["space_id"], "bob", actor="alice") is True
    assert store.remove_member(a["space_id"], "bob", actor="alice") is False
    with pytest.raises(IsolationError):
        store.resolve_space_context(a["space_id"], "bob")
    with pytest.raises(ValueError):
        store.add_member(a["space_id"], "x", "superuser", actor="boss")


def test_member_cannot_rename_or_delete_company(store):
    a = store.create_company("公司A", "boss")
    store.add_member(a["space_id"], "alice", "viewer", actor="boss")
    assert store.rename_company(a["company_id"], "改名", ["alice"]) is None
    assert store.delete_company(a["company_id"], ["alice"]) is False
    assert store.get_company(a["company_id"], ["boss"])["name"] == "公司A"


def test_legacy_db_backfill_idempotent(tmp_path):
    # 存量库（无 membership 表时建的公司）打开即回填 owner，重复打开不重复。
    p = tmp_path / "legacy.db"
    conn = sqlite3.connect(p)
    conn.executescript(
        "CREATE TABLE companies(company_id TEXT PRIMARY KEY, name TEXT NOT NULL,"
        " owner TEXT NOT NULL, created_at REAL NOT NULL);"
        "CREATE TABLE company_spaces(space_id TEXT PRIMARY KEY,"
        " company_id TEXT NOT NULL UNIQUE, name TEXT NOT NULL,"
        " created_at REAL NOT NULL);"
        "INSERT INTO companies VALUES('co-1','老公司','boss',1.0);"
        "INSERT INTO company_spaces VALUES('sp-1','co-1','老公司',1.0);")
    conn.commit(); conn.close()
    for _ in range(2):
        s = CompanySpaceStore(p)
        members = s.list_members("sp-1")
        assert [(m["principal_id"], m["role"]) for m in members] == [("boss", "owner")]
        assert s.resolve_space_context("sp-1", "boss").role == "owner"
        s.close()
