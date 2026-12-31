"""permission-check 2026-12-26: permission centre judgement.

Registration: docs/PERMISSION-CHECK-20261226.md. Identity
permissions/scope is identity-check's authority, decider/approvers
owner-check's, policy shape policy-check's; not retested here.
"""
import json
import sqlite3

import pytest

from src.common.permission_value import (
    agent_ids_or_empty, claim_ids_or_empty, flag_or_none,
    grants_or_empty, rules_or_empty)
from src.permission_center.service import (
    CATEGORIES, PermissionCenterService, PermissionValidationError, validate_rules)
from src.permission_center.store import PermissionCenterStore


@pytest.fixture()
def svc(tmp_path):
    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    return PermissionCenterService(
        store=store, agent_exists=lambda a: a in ("agent-1", "a", "alice"))


def _raw(svc, sql, args=()):
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(sql, args)
    conn.commit()
    conn.close()


def test_flag_and_collection_judgement():
    assert flag_or_none(True) is True
    assert flag_or_none(False) is False
    for bad in ("false", "true", 1, 0, None, ["x"]):
        assert flag_or_none(bad) is None, bad
    # A bare string is one id, never a set of characters.
    assert agent_ids_or_empty("alice") == {"alice"}
    assert agent_ids_or_empty(["a", " alice ", 123, None]) == {"a", "alice"}
    assert agent_ids_or_empty(123) == set()
    assert claim_ids_or_empty("claim-1") == ["claim-1"]
    assert claim_ids_or_empty(["c1", "c1", 123, None, "c2"]) == ["c1", "c2"]
    assert claim_ids_or_empty({"c1": True}) == []


def test_stored_grants_and_rules_cleaning_fail_closed():
    grants = grants_or_empty(
        {"filesystem": {"read": "granted", "delete": "GRANTED"},
         "bogus": {"read": "granted"}}, CATEGORIES)
    assert grants["filesystem"]["read"] == "granted"
    assert grants["filesystem"]["delete"] == "denied"
    assert grants_or_empty([1, 2], CATEGORIES)["filesystem"]["read"] == "denied"
    assert grants_or_empty({"filesystem": "granted"},
                           CATEGORIES)["filesystem"]["read"] == "denied"
    # Stored deny survives case drift; duplicate normalised keys keep
    # the stricter decision; reserved/sensitive auto is dropped.
    rules = rules_or_empty(
        {"Delete": "DENY", "delete": "auto", "payment": "auto",
         "send_email": "auto", "read": "auto", "junk": "maybe",
         123: "auto"},
        reserved={"payment"}, sensitive={"send_email"})
    assert rules == {"delete": "deny", "read": "auto"}
    assert rules_or_empty(["delete"], reserved=set(), sensitive=set()) == {}


def test_false_string_flags_never_grant_or_approve(svc):
    preview = svc.grant_all("agent-1", confirm="false")
    assert preview["requires_confirmation"] is True
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False
    with pytest.raises(PermissionValidationError):
        svc.set_paused("agent-1", "false")
    req = svc.create_approval_request("agent-1", "t")
    with pytest.raises(PermissionValidationError):
        svc.decide_approval_request(
            req["request_id"], "false", decided_by="mallory",
            approver_authorized="false")
    with pytest.raises(PermissionValidationError):
        svc.decide_approval_request(
            req["request_id"], True, decided_by=["hughes"],
            approver_authorized=True)
    assert svc.list_approval_requests()[0]["status"] == "pending"
    svc2 = PermissionCenterService(
        store=svc.store, availability={"filesystem": "false"},
        agent_exists=lambda a: True)
    assert svc2.availability["filesystem"] is False


def test_profile_policy_shape_judgement(svc):
    for bad_name in (["x"], "", "  ", "a\nb", "x" * 129, 123):
        with pytest.raises(PermissionValidationError):
            svc.create_profile(bad_name)
        with pytest.raises(PermissionValidationError):
            svc.create_policy(bad_name)
    with pytest.raises(PermissionValidationError):
        svc.create_profile("p", is_template="false")
    with pytest.raises(PermissionValidationError):
        svc.create_profile("p", description=["x"])
    with pytest.raises(PermissionValidationError):
        svc.create_profile("p", description="x" * 2001)
    profile = svc.create_profile(" 研究员 ", description="ok")
    assert profile["name"] == "研究员"
    with pytest.raises(PermissionValidationError):
        svc.update_profile(profile["profile_id"], name="")
    with pytest.raises(PermissionValidationError):
        svc.update_profile(profile["profile_id"], description=["x"])
    policy = svc.create_policy("策略")
    with pytest.raises(PermissionValidationError):
        svc.update_policy(policy["policy_id"], name="a\nb")


def test_rules_write_judgement_no_downgrade():
    assert validate_rules({"delete": "deny", "DELETE": "auto"}) == {
        "delete": "deny"}
    assert validate_rules({"delete": "auto", "Delete": "ask"}) == {
        "delete": "ask"}
    for bad in ({123: "auto"}, {"a\nb": "auto"}, {"": "auto"},
                {"x" * 65: "auto"}, {("a",): "auto"}):
        with pytest.raises(PermissionValidationError):
            validate_rules(bad)


def test_bare_string_agent_ids_and_evaluate_shape(svc):
    svc.set_agent_permission("a", "readonly")
    svc.set_agent_permission("alice", "readonly")
    rows = svc.list_agent_permissions("alice")
    assert [r["agent_id"] for r in rows] == ["alice"]
    with pytest.raises(PermissionValidationError):
        svc.evaluate("agent-1", [], "read")
    with pytest.raises(PermissionValidationError):
        svc.evaluate("agent-1", "filesystem", [])
    with pytest.raises(PermissionValidationError):
        svc.evaluate("agent-1", "filesystem", "read",
                     operation_type=["payment"])
    with pytest.raises(PermissionValidationError):
        svc.evaluate("agent-1", "filesystem", "read", resource=["x"],
                     create_request=True)


def test_approval_request_shape_judgement(svc):
    for kwargs in ({"title": ["t"]}, {"title": ""}, {"title": "a\nb"},
                   {"title": "x" * 1001},
                   {"title": "t", "detail": ["x"]},
                   {"title": "t", "detail": "x" * 5001},
                   {"title": "t", "category": ["vault"], "action": "use"},
                   {"title": "t", "category": "vault",
                    "action": "a\nb"},
                   {"title": "t", "session_id": ["s"]},
                   {"title": "t", "resource": ["r"]},
                   {"title": "t", "space_id": ["s"]}):
        with pytest.raises(PermissionValidationError):
            svc.create_approval_request("agent-1", **kwargs)
    req = svc.create_approval_request(
        "agent-1", "正常标题", category="filesystem", action="read",
        detail="说明", session_id="s1", resource="vault/entry/1",
        space_id="")
    assert req["status"] == "pending"


def test_stored_bad_rows_do_not_crash_or_fail_open(svc):
    svc.set_global_default(
        grants={"filesystem": {"read": "granted", "delete": "granted"}},
        approval_mode="auto_all")
    _raw(svc, "UPDATE global_defaults SET approval_rules=?",
         (json.dumps({"Delete": "DENY"}),))
    r = svc.evaluate("agent-1", "filesystem", "delete")
    assert r["allowed"] is False and r["approval_denied"] is True
    _raw(svc, "UPDATE global_defaults SET approval_rules=?",
         (json.dumps(["delete"]),))
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    _raw(svc, "UPDATE global_defaults SET permission_grants=?,"
              " approval_rules='{}'",
         (json.dumps({"bogus": {"read": "granted"}}),))
    assert svc.get_global_default()["counts"]["granted"] == 0
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False
    _raw(svc, "UPDATE global_defaults SET permission_grants=?",
         (json.dumps([1, 2]),))
    assert svc.configuration_state("agent-1")["permission_configured"] is False
    profile = svc.create_profile("x")
    _raw(svc, "UPDATE permission_profiles SET grants=?, is_template='false'"
              " WHERE profile_id=?",
         (json.dumps({"filesystem": "granted"}), profile["profile_id"]))
    view = svc.list_profiles()[0]
    assert view["counts"]["granted"] == 0
    assert view["is_template"] is False
    svc.set_agent_permission("agent-1", "custom",
                             grants={"filesystem": {"read": "granted"}})
    _raw(svc, "UPDATE agent_permissions SET grants=?, paused='false'"
              " WHERE agent_id='agent-1'",
         (json.dumps({"filesystem": "granted"}),))
    view = svc.get_agent_permission("agent-1")
    assert view["counts"]["granted"] == 0 and view["paused"] is False


def test_store_id_and_limit_shape(svc):
    store = svc.store
    assert store.get_profile(["x"]) is None
    assert store.get_policy(["x"]) is None
    assert store.get_request(["x"]) is None
    assert store.get_agent_permission(["x"]) is None
    assert store.delete_profile(["x"]) is False
    assert store.list_audit(limit="10") is not None
    assert store.list_audit(agent_id=["x"]) == []
    assert store.list_requests(agent_id=["x"]) == []
    assert svc.release_approval_claims("no-such-claim") == []
    assert svc.finalize_approval_claims("no-such-claim") is False
