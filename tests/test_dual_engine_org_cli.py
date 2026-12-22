"""Org CLI judgement: TS sole authority (dual152 A)."""
from __future__ import annotations

import pytest

from src.cli.org_commands import Member, OrgManager, OrgRole, Team
from src.dual_engine import org_cli as contract


def _manager() -> OrgManager:
    manager = OrgManager.__new__(OrgManager)
    manager._teams = {
        "exec": Team("exec", "Executive", None, "", "m1", ["m1"]),
        "eng": Team("eng", "Engineering", "exec", "", "m2", ["m2", "m3"]),
    }
    manager._members = {
        "m1": Member("m1", "Alice", OrgRole.CTO, "", "exec", False, 90.0),
        "m2": Member("m2", "Bob", OrgRole.DIRECTOR, "", "eng", False, 80.0),
        "m3": Member("m3", "agent-1", OrgRole.LEAD, "", "eng", True, 100.0),
    }
    return manager


def test_contract_methods_and_envelope():
    assert frozenset({
        "tree", "teams", "members", "add_gate", "remove_gate",
        "roles", "capacity", "performance",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_org_judgement_through_core():
    manager = _manager()
    tree = manager.get_org_tree()
    assert tree["root"] == "top"
    assert tree["teams"][0]["children"][0]["team_id"] == "eng"
    assert tree["teams"][0]["manager"]["name"] == "Alice"
    assert [t["team_id"] for t in manager.list_teams()["teams"]] == [
        "eng", "exec"]
    members = manager.list_members(team_id="eng", is_agent=True)
    assert [m["member_id"] for m in members["members"]] == ["m3"]
    roles = manager.list_roles()["roles"]
    assert roles[-1] == {"name": "cto", "level": 5, "member_count": 1}
    capacity = manager.get_capacity()
    assert capacity["total_capacity_pct"] == 270.0
    assert capacity["avg_capacity_pct"] == 90.0
    assert capacity["by_team"]["eng"]["avg_capacity"] == 90.0
    assert manager.get_performance()["scope"] == "organization"
    with pytest.raises(ValueError, match="Team not found"):
        manager.add_member("X", "lead", team_id="nope")
    with pytest.raises(ValueError, match="not a valid OrgRole"):
        manager.add_member("X", "bogus-role")
    assert manager.remove_member("m3")["status"] == "removed"
    assert manager._teams["eng"].member_ids == ["m2"]


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.OrgCliContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    manager = _manager()
    with pytest.raises(contract.OrgCliContractError):
        manager.list_teams()
    with pytest.raises(contract.OrgCliContractError):
        manager.get_capacity()
