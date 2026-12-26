"""Owner judgement check 2026-12-26 (docs/OWNER-CHECK-20261226.md).

Owner/human judgement was copied per surface: two approval modules
each kept their own human-principal set, approvers stored as a bare
string matched by substring (``"ali" in "alice"`` could decide),
create_company accepted an empty or ``role:owner`` creator (the
reserved Casbin role name add_member rejects) leaving an orphan or
namespace-colliding owner membership, channel whitelist sender ids
were str()-ified (stock ``None`` became member ``"None"``), and
bind_space_scope bool()-ified can_administer (``"false"`` granted).
"""
from __future__ import annotations

import json

import pytest

from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, decider_allowed,
    is_human_principal, owner_principal_or_none)


def test_human_principal_and_decider_authority():
    assert is_human_principal("owner")
    assert is_human_principal(" Hughes ")
    assert is_human_principal("human:human")
    assert not is_human_principal("alice")
    assert not is_human_principal(["owner"])
    assert not is_human_principal("")
    # Self-decision refused; human same-name exception; empty refused.
    assert not decider_allowed("alice", " Alice ")
    assert not decider_allowed("alice", "human:alice")
    assert decider_allowed("alice", "bob")
    assert decider_allowed("owner", "owner")
    assert decider_allowed("hughes", " Hughes ")
    assert not decider_allowed("alice", "")
    assert not decider_allowed("alice", None)
    assert not decider_allowed("alice", ["bob"])


def test_owner_principal_authority():
    assert owner_principal_or_none(" alice ") == "alice"
    assert owner_principal_or_none("human:alice") == "alice"
    for bad in ("", "  ", None, ["alice"], True, "role:owner",
                "human:role:admin", "Role:Admin", "a\nb", "x" * 129):
        assert owner_principal_or_none(bad) is None, repr(bad)


def test_approvers_shape_authority():
    assert approvers_or_none(None) == frozenset()
    assert approvers_or_none([]) == frozenset()
    assert approvers_or_none(["alice", " human:bob "]) == {
        "alice", "bob"}
    # Bare string is not a one-person list; invalid shape is None
    # (fail-closed), never an empty list that falls back to owner.
    for bad in ("alice", {"alice": 1}, ["alice", None], [123],
                ["role:owner"], "alice,bob"):
        assert approvers_or_none(bad) is None, repr(bad)


def test_channel_sender_authority():
    assert channel_sender_or_none("telegram", 12345) == "12345"
    assert channel_sender_or_none("telegram", " -100123 ") == "-100123"
    for bad in (True, 12.0, ["123"], None, "", "a b", "x" * 65):
        assert channel_sender_or_none("telegram", bad) is None, repr(bad)
    assert channel_sender_or_none(
        "whatsapp", "whatsapp:+86 138-0000-0000") == \
        "whatsapp:+8613800000000"
    assert channel_sender_or_none(
        "whatsapp", "+1 (415) 555-0132") == "whatsapp:+14155550132"
    for bad in (123, True, None, "", "whatsapp:abc", "+123"):
        assert channel_sender_or_none("whatsapp", bad) is None, repr(bad)
    assert channel_sender_or_none("discord", "123") is None


def test_approval_approvers_string_no_substring_decide():
    from src.gateway.ai_management import GoalViewer
    from src.gateway.approvals import approval_can_decide, approval_visible_to

    approval = {"kind": "workflow", "status": "pending",
                "approvers": "alice", "owner_account_id": "alice"}
    ali = GoalViewer(principal="ali", subtree=("ali",))
    assert approval_can_decide(approval, ali) is False
    assert approval_visible_to(approval, ali) is False
    # Invalid approvers shape must not fall back to owner decide.
    alice = GoalViewer(principal="alice", subtree=("alice",))
    assert approval_can_decide(approval, alice) is False
    # Well-formed list still decides.
    good = dict(approval, approvers=["alice"])
    assert approval_can_decide(good, alice) is True


def test_create_company_owner_judgement(tmp_path):
    from src.company_space.store import CompanySpaceStore

    store = CompanySpaceStore(str(tmp_path / "co.db"))
    for bad in ("", "  ", None, ["alice"], "role:owner",
                "human:role:admin"):
        with pytest.raises(ValueError):
            store.create_company("Acme", bad)
    company = store.create_company("Acme", " human:alice ")
    assert company["owner"] == "alice"
    member = store.get_membership(company["space_id"], "alice")
    assert member["role"] == "owner"
    store.close()


def test_channel_whitelist_stock_and_sender_judgement(tmp_path):
    from src.ai import channels

    path = tmp_path / "wl.json"
    path.write_text(json.dumps({"whitelist": {
        "telegram": [None, True, ["x"], "12345"],
        "whatsapp": ["+86 138-0000-0000", None],
    }}), encoding="utf-8")
    assert channels.effective_whitelist("telegram", path) == ["12345"]
    assert channels.effective_whitelist("whatsapp", path) == [
        "whatsapp:+8613800000000"]
    assert channels.is_whitelisted(
        "whatsapp", "whatsapp:+8613800000000", path)
    with pytest.raises(ValueError):
        channels.add_to_whitelist("telegram", ["123"], path=path)
    with pytest.raises(ValueError):
        channels.add_to_whitelist("whatsapp", "abc", path=path)


def test_bind_space_scope_administer_judgement():
    from src.ai.runtime_scope import bind_space_scope, current_scope

    with pytest.raises(ValueError):
        with bind_space_scope("sp-1", actor_id="alice",
                              can_administer="false"):
            pass
    with pytest.raises(ValueError):
        with bind_space_scope("sp-1", actor_id="  "):
            pass
    with bind_space_scope("sp-1", actor_id="alice",
                          owner_id=" human:bob ",
                          can_administer=False):
        scope = current_scope()
        assert scope.owner.id == "bob"
        assert scope.can_administer is False
