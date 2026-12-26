"""Connect Apps 下一片 fail-closed：损坏过期/停用 grant/撤销指纹/授权面异常。"""
import json
import pytest
from src.integrations.connect_apps import (
    ConnectAppsService, ToolNotAuthorizedError)
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault, TokenRefreshError)

SPACES = {"space-a": "comp-a", "space-b": "comp-b"}

def _validator(meta, owners=None):
    if meta.get("space_id") not in SPACES:
        raise LookupError("space_not_found")

@pytest.fixture()
def svc(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    return ConnectAppsService(
        center, space_validator=_validator,
        agent_in_space=lambda a, s: s == "space-a",
        upstream_verifier=lambda service_id, key: True)

def _connected(svc, key="key-aaa"):
    a = svc.create_account("notion", label="主", owner_principal="hughes",
                           space_id="space-a", company_id="comp-a")
    return svc.connect_api_key(a["account_id"], api_key=key, actor="hughes")

def test_corrupt_expires_at_not_returned(svc):
    a = _connected(svc)
    svc.vault.set(a["credential_ref"], json.dumps(
        {"access_token": "tok", "expires_at": "garbage"}))
    with pytest.raises(TokenRefreshError):
        svc.valid_access_token_for_service("notion", space_id="space-a")

def test_disabled_space_grant_not_visible(svc):
    a = _connected(svc)
    svc.set_space_grant(a["account_id"], space_id="space-b",
                        max_access="read", enabled=True)
    svc.set_space_grant(a["account_id"], space_id="space-b",
                        max_access="read", enabled=False)
    assert svc.credential_material_for_service(
        "notion", space_id="space-b") is None

def test_none_space_grant_not_visible(svc):
    a = _connected(svc)
    svc.set_space_grant(a["account_id"], space_id="space-b",
                        max_access="none", enabled=True)
    assert svc.credential_material_for_service(
        "notion", space_id="space-b") is None

def test_revoked_fingerprint_material_refused(svc):
    a = _connected(svc)
    svc.revoke_account(a["account_id"], actor="hughes")
    # 模拟旧凭证被塞回 vault 且状态被误置 connected
    svc.vault.set(a["credential_ref"], "key-aaa")
    with svc._conn() as c:
        svc._set_status(c, a["account_id"], "connected", credential_ref=a["credential_ref"])
    assert svc.credential_material_for_service(
        "notion", space_id="space-a") is None

def test_corrupt_expires_credential_for_tool_refused(svc):
    a = _connected(svc)
    svc.set_tool_grant(a["account_id"], agent_id="agent-a",
                       tool_id="notion.search", access="read",
                       policy="allow")
    svc.vault.set(a["credential_ref"], json.dumps(
        {"access_token": "tok", "expires_at": "garbage"}))
    with pytest.raises(ToolNotAuthorizedError):
        svc.credential_for_tool(a["account_id"], agent_id="agent-a",
                                tool_id="notion.search",
                                space_id="space-a")

def test_permission_evaluate_exception_denies(svc):
    a = _connected(svc)
    svc.set_tool_grant(a["account_id"], agent_id="agent-a",
                       tool_id="notion.search", access="read",
                       policy="allow")
    class Boom:
        def evaluate(self, *args, **kw):
            raise RuntimeError("pc down")
    svc._permission_service = Boom()
    d = svc.authorize(a["account_id"], agent_id="agent-a",
                      tool_id="notion.search", space_id="space-a")
    assert d["allowed"] is False
    assert d["level"] == "permission_center"
