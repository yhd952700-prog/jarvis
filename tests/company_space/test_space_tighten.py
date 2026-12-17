"""space-tighten: 祖先无 membership 不得借下属进 Space（两公司越权）。

背景：各面曾把 context.subtree 整棵传给 get_space(owners=...)，
store 把「子树任一人 owner/member」算作调用者可见。非 root 祖先
账号因此能进下属的 Space；被邀成员在 effective_space_scope 反被拒。
收紧：非 root 只认本人 membership，root 保留子树管理视图。
"""
import pytest
from fastapi import HTTPException

from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway.account_context import AccountContext
from src.gateway.space_guard import (effective_space_scope,
                                     require_space_context, space_principals)
from src.kernels.identity import _accounts


def _ctx(principal, subtree, root=False):
    node = _accounts.AccountNode(
        principal=principal, parent_id=None if root else "boss",
        depth=0 if root else 1, root_id="boss")
    return AccountContext(principal=principal, node=node,
                          subtree=tuple(subtree))


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    _reset_company_space_store()
    store = get_company_space_store()
    # 甲公司 owner=alice（manager 的下属），乙公司 owner=bob。
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")
    yield store, a, b
    _reset_company_space_store()


def test_ancestor_without_membership_denied(env):
    store, a, _b = env
    # manager 非 root，子树含 alice（甲 owner）——旧口径可进，现 404。
    mgr = _ctx("manager", ["manager", "alice"])
    assert space_principals(mgr) == ["manager"]
    assert store.get_space(a["space_id"], space_principals(mgr)) is None
    with pytest.raises(HTTPException) as ei:
        require_space_context(mgr, a["space_id"])
    assert ei.value.status_code == 404
    with pytest.raises(HTTPException):
        effective_space_scope(mgr, a["space_id"])


def test_invited_member_and_owner_pass(env):
    _store, a, _b = env
    carol = _ctx("carol", ["carol"])
    assert require_space_context(carol, a["space_id"]).role == "viewer"
    assert effective_space_scope(carol, a["space_id"]) == a["space_id"]
    alice = _ctx("alice", ["alice"])
    assert require_space_context(alice, a["space_id"]).role == "owner"


def test_two_company_isolation(env):
    _store, a, b = env
    alice = _ctx("alice", ["alice"])
    with pytest.raises(HTTPException) as ei:
        require_space_context(alice, b["space_id"])
    assert ei.value.status_code == 404
    # 省略 space_id：成员只看 global_legacy，不得全集。
    assert effective_space_scope(alice, None) == ""
    assert effective_space_scope(alice, "") == ""


def test_root_management_view_retained(env):
    _store, a, b = env
    boss = _ctx("boss", ["boss", "alice", "bob"], root=True)
    assert require_space_context(boss, a["space_id"]).role == "owner"
    assert require_space_context(boss, b["space_id"]).role == "owner"
    assert effective_space_scope(boss, None) is None


def test_viewer_cannot_write_records_role_gate(env):
    _store, a, _b = env
    carol = _ctx("carol", ["carol"])
    with pytest.raises(HTTPException) as ei:
        require_space_context(carol, a["space_id"],
                              ("owner", "admin", "member"))
    assert ei.value.status_code == 403


def test_removed_member_immediately_denied(env):
    store, a, _b = env
    carol = _ctx("carol", ["carol"])
    assert require_space_context(carol, a["space_id"]).role == "viewer"
    store.remove_member(a["space_id"], "carol", actor="alice")
    with pytest.raises(HTTPException) as ei:
        require_space_context(carol, a["space_id"])
    assert ei.value.status_code == 404


def test_restart_retention_and_idempotent_backfill(env, tmp_path):
    store, a, _b = env
    store.add_record(a["space_id"], "task", "保留")
    _reset_company_space_store()
    store2 = get_company_space_store()  # 重开同库 = 重启保留
    assert store2.get_membership(a["space_id"], "carol")["role"] == "viewer"
    assert [r["payload"] for r in store2.records(a["space_id"])] == ["保留"]
    # 回填幂等：再开一次不重复 membership、不改角色。
    _reset_company_space_store()
    store3 = get_company_space_store()
    members = store3.list_members(a["space_id"])
    assert [(m["principal_id"], m["role"]) for m in members] == [
        ("alice", "owner"), ("carol", "viewer")]
