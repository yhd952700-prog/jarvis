"""Grant check 2026-12-26 guards (docs/GRANT-CHECK-20261226.md)."""
import sqlite3

import pytest

from src.common.grant_value import (
    grant_id_or_none, grant_ids_or_none, stored_enabled, true_flag)


def _svc(tmp_path):
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    spaces = {"space-a": "comp-a"}

    def val(meta, owners=None):
        if meta.get("space_id") not in spaces:
            raise LookupError("space_not_found")
        if meta.get("company_id") and spaces[meta["space_id"]] != meta["company_id"]:
            raise ValueError("mismatch")

    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    svc = ConnectAppsService(
        center, space_validator=val,
        agent_in_space=lambda a, s: a == "agent-a" and s == "space-a",
        upstream_verifier=lambda s, k: True)
    acc = svc.create_account("notion", label="x", owner_principal="hughes",
                             space_id="space-a", company_id="comp-a")
    svc.connect_api_key(acc["account_id"], api_key="k", actor="hughes")
    return svc, acc["account_id"], str(tmp_path / "cc.db")


def test_authority_shapes():
    assert true_flag("false") is False and true_flag(True) is True
    assert stored_enabled("false") is False
    assert stored_enabled(1) is True and stored_enabled(True) is True
    assert stored_enabled(2) is False
    assert grant_id_or_none(" agent-a ") == "agent-a"
    assert grant_id_or_none(["x"]) is None
    assert grant_id_or_none("a\nb") is None
    assert grant_ids_or_none("alice") == ["alice"]
    assert grant_ids_or_none(["a", ["b"]]) is None
    assert grant_ids_or_none(None) == []


def test_connect_grant_write_shapes(tmp_path):
    svc, aid, _ = _svc(tmp_path)
    with pytest.raises(ValueError):
        svc.set_space_grant(aid, space_id="space-a", enabled="false")
    with pytest.raises(ValueError):
        svc.set_space_grant(aid, space_id=["space-a"])
    with pytest.raises(ValueError):
        svc.set_tool_grant(aid, agent_id=["x"], tool_id="t")
    with pytest.raises(ValueError):
        svc.set_tool_grant(aid, agent_id="agent-a", tool_id="t",
                           actor=["mallory"])
    got = svc.set_tool_grant(aid, agent_id=" agent-a ", tool_id=" tool1 ")
    assert got["agent_id"] == "agent-a" and got["tool_id"] == "tool1"
    assert svc.space_grants(["x"]) == []
    assert svc.tool_grants(aid, agent_id=["x"]) == []


def test_visible_bots_and_authorize_flags(tmp_path):
    svc, aid, _ = _svc(tmp_path)
    got = svc.set_visible_bots(aid, "agent-a")
    assert got["visible_bots"] == ["agent-a"]
    assert [(g["agent_id"], g["tool_id"])
            for g in svc.tool_grants(aid)] == [("agent-a", "*")]
    with pytest.raises(ValueError):
        svc.set_visible_bots(aid, [["agent-a"]])
    # failed replace must not wipe existing grants
    assert svc.tool_grants(aid)
    svc.set_space_grant(aid, space_id="space-a", max_access="read",
                        enabled=True)
    denied = svc.authorize(aid, agent_id="agent-a", tool_id="t",
                           operation="read", space_id="space-a",
                           principal="mallory", is_root="false")
    assert denied["allowed"] is False
    ok = svc.authorize(aid, agent_id="agent-a", tool_id="t",
                       operation="read", space_id="space-a",
                       principal="hughes")
    assert ok["allowed"] is True
    garbage = svc.authorize(aid, agent_id=["agent-a"], tool_id="t",
                            operation="read", space_id="space-a",
                            principal="hughes")
    assert garbage["allowed"] is False


def test_stored_garbage_grants_deny(tmp_path):
    svc, aid, path = _svc(tmp_path)
    conn = sqlite3.connect(path)
    conn.execute(
        "INSERT OR REPLACE INTO connection_space_grants"
        " VALUES(?,?,?,?,?,?,?)",
        (aid, "space-a", "comp-a", "bogus", "false", "x", 0))
    conn.execute(
        "INSERT OR REPLACE INTO connection_tool_grants"
        " VALUES(?,?,?,?,?,?,?)",
        (aid, "agent-a", "tool1", "bogus", "bogus", "x", 0))
    conn.commit()
    conn.close()
    assert svc.space_grants(aid)[0]["enabled"] is False
    denied = svc.authorize(aid, agent_id="agent-a", tool_id="tool1",
                           operation="read", space_id="space-a",
                           principal="hughes")
    assert denied["allowed"] is False
    # garbage policy alone (valid space grant) also denies
    svc.set_space_grant(aid, space_id="space-a", max_access="write",
                        enabled=True)
    denied2 = svc.authorize(aid, agent_id="agent-a", tool_id="tool1",
                            operation="read", space_id="space-a",
                            principal="hughes")
    assert denied2["allowed"] is False


def test_rbac_grant_shapes():
    from src.kernels.security import AccessDecision, RBACRole, SecurityEngine
    eng = SecurityEngine()
    assert eng.grant_rbac_role("bob", "admin") is False
    assert eng.grant_rbac_role(["bob"], RBACRole.ADMIN) is False
    assert eng.grant_rbac_role("", RBACRole.ADMIN) is False
    assert eng.grant_rbac_role("bob", RBACRole.VIEWER,
                               reason=["x"]) is False
    assert eng._principal_roles.get("bob") in (None, set())
    assert eng.grant_rbac_role("bob", RBACRole.VIEWER) is True
    assert eng.revoke_rbac_role("bob", "viewer") is False
    assert eng.check_rbac(["bob"], "x") == AccessDecision.DENY
    # bare-string roles must not substring-match a required role
    eng.set_principal_roles("eve", "administrator")
    eng._rbac_rules["perm"] = type("R", (), {
        "role": RBACRole.ADMIN, "enabled": True})()
    assert eng.check_rbac("eve", "perm") == AccessDecision.DENY
    eng.set_principal_roles("eve", {RBACRole.ADMIN})
    assert eng.check_rbac("eve", "perm") == AccessDecision.ALLOW
    eng.set_principal_attributes(["eve"], {"a": 1})
    eng.set_principal_scope(["eve"], "L7")


def test_gdpr_consent_shapes():
    from src.compliance.gdpr import ConsentManager
    cm = ConsentManager()
    rec = cm.grant_consent("u1", "marketing", scope="marketing")
    assert rec.scope == ["marketing"]
    assert cm.has_consent("u1", "marketing", scope="mark") is False
    assert cm.has_consent("u1", "marketing", scope="marketing") is True
    with pytest.raises(ValueError):
        cm.grant_consent(["u"], "m")
    with pytest.raises(ValueError):
        cm.grant_consent("u2", "")
    with pytest.raises(ValueError):
        cm.grant_consent("u2", "m", expires_in="3600")
    with pytest.raises(ValueError):
        cm.grant_consent("u2", "m", expires_in=-5)
    with pytest.raises(ValueError):
        cm.grant_consent("u2", "m", scope=[["x"]])
    assert cm.has_consent(["u1"], "marketing") is False
    assert cm.withdraw_consent(["u1"], "marketing") is None
    assert cm.get_consent_history(["u1"]) == []
