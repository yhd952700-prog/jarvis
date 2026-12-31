"""member-check-e 2026-12-27: space_guard member gates residual.

Probe-proven before fix: is_root="false"/1 read root on every
member gate (entity/agent/name/group/goal/artifact/viewer/
owner-admin/effective-scope), container space/principal/agent
str()-rode as repr lookup keys, garbage agent id read unbound,
bare-string/dict goal assignees and dict tasks hid space-bound
assignments, garbage group refs crashed, one garbage membership
row killed the visible-space list, missing is_root read
unlimited scope, garbage principal read root in a zero-account
tree.  Judgement extends src/common/member_value.py; legacy
empty space/agent/name still follows the old owner rule, stock
bad rows are skipped, never rewritten.
"""
from __future__ import annotations

import types

import pytest
from fastapi import HTTPException

import src.company_space as cs
from src.gateway import space_guard as sg

SECRET = "sk-member-e-secret"


class FakeStore:
    def get_membership(self, space_id, principal):
        assert isinstance(space_id, str) and SECRET not in space_id
        assert isinstance(principal, str) and SECRET not in principal
        return {"role": "member"} if (space_id, principal) == ("s1", "alice") else None

    def bot_binding(self, agent_id):
        assert isinstance(agent_id, str) and SECRET not in agent_id
        return {"space_id": "s1"} if agent_id == "bot1" else None

    def resolve_space_context(self, *a):
        raise cs.IsolationError("no")

    def list_memberships(self, principal):
        if principal != "alice":
            return []
        return [{"space_id": "s1"}, {"space_id": {"api_key": SECRET}},
                {"space_id": "x" * 100000}, "junk", {"space_id": "s1"},
                {"space_id": "s2"}]

    def get_space(self, space_id, owners=None):
        return {"space_id": "s1", "company_id": "c1"} if space_id == "s1" else None

    def bots_in_space(self, space_id):
        return [{"bot_id": "bot1"}, {"bot_id": {"api_key": SECRET}},
                "junk", {"bot_id": "bot2"}]


@pytest.fixture(autouse=True)
def fake_store(monkeypatch):
    monkeypatch.setattr(cs, "get_company_space_store", lambda: FakeStore())


def ctx(**kw):
    base = dict(principal="bob", subtree=("bob", "alice"),
                is_root=False, standalone=False)
    base.update(kw)
    return types.SimpleNamespace(**base)


def test_entity_agent_gates_judge_root_and_ids():
    assert sg.entity_space_member_ok("alice", "s1") is True
    assert sg.entity_space_member_ok("bob", "s1") is False
    assert sg.entity_space_member_ok("bob", "") is True  # legacy
    assert sg.entity_space_member_ok("bob", None) is True
    assert sg.entity_space_member_ok("bob", "s1", is_root=True) is True
    for bad_root in ("false", "true", 1, [], {"k": SECRET}):
        assert sg.entity_space_member_ok("bob", "s1", is_root=bad_root) is False
        assert sg.agent_space_member_ok("bob", "bot1", is_root=bad_root) is False
    for bad in ({"api_key": SECRET}, ["s1"], "x" * 100000, "a b", 42):
        assert sg.entity_space_member_ok("alice", bad) is False
        assert sg.agent_space_member_ok("alice", bad) is False
    assert sg.entity_space_member_ok({"api_key": SECRET}, "s1") is False
    assert sg.agent_space_member_ok("bob", "bot1") is False
    assert sg.agent_space_member_ok("alice", "bot1") is True
    assert sg.agent_space_member_ok("bob", "free-bot") is True
    assert sg.agent_space_member_ok("bob", "") is True


def test_goal_group_artifact_gates_judge_shapes():
    bound = {"assigned_employee_id": "bot1"}
    assert sg.goal_space_member_ok("alice", bound) is True
    assert sg.goal_space_member_ok("bob", bound) is False
    assert sg.goal_space_member_ok("bob", bound, is_root="false") is False
    assert sg.goal_space_member_ok("bob", {}) is True
    # bare string is ONE assignee name, never char-split hiding
    seen = []
    orig = sg.agent_name_space_member_ok
    sg.agent_name_space_member_ok = lambda pr, n, **kw: seen.append(n) or n != "bot1"
    try:
        assert sg.goal_space_member_ok(
            "bob", {"assigned_employees": "bot1"}) is False
    finally:
        sg.agent_name_space_member_ok = orig
    assert seen == ["bot1"]
    for bad_item in ("bot1", ["bot1"], 42,
                     {"assigned_employees": {"bot1": 1}},
                     {"tasks": {"assigned_employee_id": "bot1"}},
                     {"tasks": ["junk"]},
                     {"employees": "bot1"},
                     {"employees": ["junk"]},
                     {"assigned_employee_id": {"api_key": SECRET}},
                     {"assigned_agent": {"api_key": SECRET}}):
        assert sg.goal_space_member_ok("bob", bad_item) is False, bad_item
    assert sg.goal_space_member_ok(
        "bob", {"tasks": [{"assigned_employee_id": "bot1"}]}) is False
    assert sg.artifact_goals_space_member_ok("bob", []) is True
    assert sg.artifact_goals_space_member_ok("bob", None) is True
    assert sg.artifact_goals_space_member_ok("bob", "bot1") is False
    assert sg.artifact_goals_space_member_ok("bob", [bound], is_root="false") is False
    assert sg.artifact_goals_space_member_ok("alice", [bound]) is True

    class WB:
        def __init__(self, refs):
            self.refs = refs

        def group_member_refs(self, gid):
            return self.refs

    good = [{"id": "bot1", "space_id": "s1"}]
    assert sg.bot_group_space_member_ok("alice", "g1", workbench=WB(good)) is True
    assert sg.bot_group_space_member_ok("bob", "g1", workbench=WB(good)) is False
    assert sg.bot_group_space_member_ok(
        "bob", "g1", is_root="false", workbench=WB(good)) is False
    for bad_refs in ("bot1", {"id": "bot1"}, ["junk"], [42], None):
        assert sg.bot_group_space_member_ok(
            "alice", "g1", workbench=WB(bad_refs)) is False
    assert sg.bot_group_space_member_ok(
        "alice", {"api_key": SECRET}, workbench=WB(good)) is False


def test_principal_sets_and_visible_spaces_judge_shapes():
    assert sg.space_principals(ctx()) == ["bob"]
    assert sg.space_principals(ctx(is_root="false")) == ["bob"]
    assert sg.space_principals(ctx(is_root=True)) == ["alice", "bob"]
    assert sg.space_principals(ctx(principal={"api_key": SECRET})) == []
    assert sg.viewer_space_principals(ctx(is_root="false"),
                                      owners=["bob", "alice"]) == ["bob"]
    assert sg.viewer_space_principals(ctx(standalone="false"),
                                      owners=["bob", "alice"]) == ["bob"]
    assert sg.viewer_space_principals(None, owners="alice") == ["alice"]
    assert sg.viewer_space_principals(None, owners={"alice": 1}) == []
    assert sg.viewer_visible_space_ids(ctx(is_root="false")) == []
    assert sg.viewer_visible_space_ids(ctx(principal="alice")) == ["s1", "s2"]
    assert sg.viewer_visible_space_ids(ctx(is_root=True)) is None
    assert sg.viewer_visible_space_ids(None) is None


def test_root_surfaces_and_scope_judge_shapes():
    with pytest.raises(HTTPException):
        sg.require_owner_admin(ctx(is_root="false"))
    sg.require_owner_admin(ctx(is_root=True))
    assert sg.effective_space_scope(ctx(is_root="false"), None) == ""
    assert sg.effective_space_scope(
        types.SimpleNamespace(principal="bob", subtree=("bob",)), None) == ""
    assert sg.effective_space_scope(ctx(is_root=True), None) is None
    assert sg.effective_space_scope(ctx(), "") == ""
    with pytest.raises(HTTPException):
        sg.effective_space_scope(ctx(is_root=True), {"api_key": SECRET})
    assert sg.own_bot_ids(ctx(is_root=True)) is None
    assert sg.principal_is_root({"api_key": SECRET}) is False
    assert sg.principal_is_root("") is False
    assert sg.principal_is_root("x" * 100000) is False


def test_space_context_and_agent_surfaces_judge_shapes(monkeypatch):
    # root-equivalent branch: bare-string required role is ONE role
    root = ctx(principal="alice", is_root=True)
    # resolve fails (fake store has no resolve) -> root branch
    got = sg.require_space_context(root, "s1", "owner")
    assert got.role == "owner"
    with pytest.raises(HTTPException):
        sg.require_space_context(ctx(is_root="false"), "s1")
    with pytest.raises(HTTPException):
        sg.require_space_context(root, {"api_key": SECRET})
    with pytest.raises(HTTPException):
        sg.assert_agent_in_space({"api_key": SECRET}, "s1")
    with pytest.raises(HTTPException):
        sg.assert_agent_in_space("bot1", {"api_key": SECRET})
    sg.assert_agent_in_space("bot1", "s1")
    sg.assert_agent_in_space("bot1", None)
    with pytest.raises(HTTPException):
        sg.require_existing_space({"api_key": SECRET})
    sg.require_existing_space(None)
    assert sg.space_bot_ids_owned(root, "s1") == {"bot1", "bot2"}
    assert sg.space_bot_ids_owned(root, None) is None
