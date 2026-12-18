"""连接应用中心后端线测试：八状态/多账号/撤销旧凭证拒绝/
三级权限 Read-Write 四策略/多公司 Space 隔离/健康异常中心。"""
import json
import pathlib
import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.integrations.connect_apps import (
    ACCOUNT_STATUSES, ConnectAppsService, RevokedCredentialError,
    ToolNotAuthorizedError,
)
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault,
)

SPACES = {"space-a": "comp-a", "space-b": "comp-b"}
AGENT_SPACE = {"agent-a": "space-a", "agent-b": "space-b"}


def _space_validator(meta, owners=None):
    space_id = meta.get("space_id")
    if space_id not in SPACES:
        raise LookupError("space_not_found")
    company_id = meta.get("company_id")
    if company_id and SPACES[space_id] != company_id:
        from src.company_space import IsolationError
        raise IsolationError("company/space mismatch")


class StubPermission:
    def __init__(self, allowed=True, requires_approval=False):
        self.allowed = allowed
        self.requires_approval = requires_approval
        self.requests = []

    def evaluate(self, agent_id, category, action, **kw):
        return {"allowed": self.allowed,
                "requires_approval": self.requires_approval,
                "capability_state": "granted" if self.allowed else "denied",
                "reason": None if self.allowed else "权限中心拒绝(测试)",
                "approval_reason": "须审批(测试)",
                "reserved_boundary": False}

    def create_approval_request(self, **kw):
        self.requests.append(kw)
        return {"request_id": "req-1", "status": "pending",
                "approver": "hughes"}


@pytest.fixture()
def svc(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    return ConnectAppsService(
        center, space_validator=_space_validator,
        agent_in_space=lambda a, s: AGENT_SPACE.get(a) == s,
        # 假上游验证通过（真端点校验由新回归测试锁定口径）
        upstream_verifier=lambda service_id, key: True)


def _connected(svc, label="主账号", key="key-aaa", space="space-a",
               owner="hughes", service="notion"):
    account = svc.create_account(
        service, label=label, owner_principal=owner,
        space_id=space, company_id=SPACES.get(space) if space else None)
    return svc.connect_api_key(account["account_id"], api_key=key,
                               actor=owner)


def test_eight_statuses_lifecycle(svc, monkeypatch):
    assert len(ACCOUNT_STATUSES) == 9  # +saved_unverified 已保存待验证
    account = svc.create_account("github", label="gh",
                                 owner_principal="hughes",
                                 space_id="space-a", company_id="comp-a")
    assert account["status"] == "not_connected"
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    start = svc.begin_oauth(account["account_id"],
                            redirect_uri="http://127.0.0.1/cb")
    assert svc.get_account(account["account_id"])["status"] == \
        "pending_authorization"
    done = svc.handle_oauth_callback(
        "github", code="c", state=start["state"],
        token_exchange=lambda p: {"access_token": "tok-1",
                                  "scope": "repo"})
    assert done["status"] == "connected"
    # degraded: 上游 probe 失败
    degraded = svc.health_check(
        account["account_id"],
        probe=lambda a, raw: (False, "upstream_500", "probe_failed"))
    assert degraded["status"] == "degraded"
    assert degraded["health"]["ok"] is False
    # 本地健康检查 ok 不升 connected（不冒充上游探活）
    local = svc.health_check(account["account_id"])
    assert local["status"] == "degraded"
    assert local["health"]["scope"] == "local"
    assert local["health"]["upstream_checked"] is False
    # 上游 probe 成功才恢复 connected
    ok = svc.health_check(account["account_id"],
                          probe=lambda a, raw: (True, "upstream_ok", ""))
    assert ok["status"] == "connected"
    assert ok["health"]["scope"] == "upstream"
    # disabled / enable
    assert svc.set_disabled(account["account_id"], True)["status"] == \
        "disabled"
    assert svc.set_disabled(account["account_id"], False)["status"] == \
        "connected"
    # expired: 过期 token
    ref = done["credential_ref"]
    svc.vault.set(ref, json.dumps(
        {"access_token": "tok-1", "expires_at": time.time() - 10}))
    expired = svc.health_check(account["account_id"])
    assert expired["status"] == "expired"
    # invalid: 凭据被删
    svc.vault.delete(ref)
    invalid = svc.health_check(account["account_id"])
    assert invalid["status"] == "invalid"
    # revoked
    assert svc.revoke_account(account["account_id"])["status"] == "revoked"
    counts = svc.status_counts()
    assert set(counts) == set(ACCOUNT_STATUSES)


def test_multi_account_independent_and_no_plaintext(svc, tmp_path):
    a = _connected(svc, label="账号一", key="key-one")
    b = _connected(svc, label="账号二", key="key-two")
    assert a["account_id"] != b["account_id"]
    assert a["credential_ref"] != b["credential_ref"]
    assert len(svc.list_accounts(service_id="notion")) == 2
    svc.revoke_account(a["account_id"], actor="hughes")
    assert svc.get_account(a["account_id"])["status"] == "revoked"
    assert svc.get_account(b["account_id"])["status"] == "connected"
    raw = pathlib.Path(svc.path).read_bytes()
    assert b"key-one" not in raw and b"key-two" not in raw
    with pytest.raises(ValueError):
        svc.create_account("notion", label="账号二",
                           owner_principal="hughes", space_id="space-a")


def test_revoked_old_credential_rejected_everywhere(svc):
    a = _connected(svc, key="old-key")
    svc.set_tool_grant(a["account_id"], agent_id="agent-a",
                       tool_id="search", access="read", policy="allow")
    assert svc.credential_for_tool(
        a["account_id"], agent_id="agent-a", tool_id="search",
        space_id="space-a", principal="hughes") == "old-key"
    svc.revoke_account(a["account_id"], actor="hughes")
    # 撤销后授权裁定拒绝
    decision = svc.authorize(a["account_id"], agent_id="agent-a",
                             tool_id="search", space_id="space-a",
                             principal="hughes")
    assert decision["allowed"] is False and decision["level"] == "status"
    # 同一旧凭证重新连接被拒（新账号也不行）
    b = svc.create_account("notion", label="新账号",
                           owner_principal="hughes", space_id="space-a")
    with pytest.raises(RevokedCredentialError):
        svc.connect_api_key(b["account_id"], api_key="old-key")
    # 新凭证可连；vault 被塞回旧凭证时取用拒绝
    svc.connect_api_key(b["account_id"], api_key="new-key")
    svc.set_tool_grant(b["account_id"], agent_id="agent-a",
                       tool_id="search", access="read", policy="allow")
    ref = svc.get_account(b["account_id"])["credential_ref"]
    svc.vault.set(ref, json.dumps({"access_token": "old-key"}))
    with pytest.raises(RevokedCredentialError):
        svc.credential_for_tool(b["account_id"], agent_id="agent-a",
                                tool_id="search", space_id="space-a",
                                principal="hughes")
    kinds = [i["kind"] for i in svc.incidents(status=None)]
    assert "revoked_credential_replay" in kinds


def test_three_level_permission_and_four_policies(svc):
    a = _connected(svc, key="k1")
    aid = a["account_id"]
    base = dict(agent_id="agent-a", tool_id="search",
                space_id="space-a", principal="hughes")
    # L3 默认拒绝（无 tool grant）
    d = svc.authorize(aid, **base)
    assert not d["allowed"] and d["level"] == "tool"
    # allow + read
    svc.set_tool_grant(aid, agent_id="agent-a", tool_id="search",
                       access="read", policy="allow")
    assert svc.authorize(aid, **base)["allowed"]
    # read 访问级不可写
    d = svc.authorize(aid, operation="write", **base)
    assert not d["allowed"] and d["level"] == "tool"
    # read_only 策略：即使 access=write 也不可写
    svc.set_tool_grant(aid, agent_id="agent-a", tool_id="search",
                       access="write", policy="read_only")
    assert svc.authorize(aid, **base)["allowed"]
    assert not svc.authorize(aid, operation="write", **base)["allowed"]
    # deny 策略
    svc.set_tool_grant(aid, agent_id="agent-a", tool_id="search",
                       access="write", policy="deny")
    assert not svc.authorize(aid, **base)["allowed"]
    # ask_each_time：须 Hughes 审批，未批不放行
    svc.set_tool_grant(aid, agent_id="agent-a", tool_id="search",
                       access="write", policy="ask_each_time")
    d = svc.authorize(aid, operation="write", **base)
    assert not d["allowed"] and d["requires_approval"]
    assert d["approver"] == "hughes"
    # L1：他人用户拒绝
    svc.set_tool_grant(aid, agent_id="agent-a", tool_id="search",
                       access="write", policy="allow")
    d = svc.authorize(aid, **{**base, "principal": "mallory"})
    assert not d["allowed"] and d["level"] == "user"
    # L2：跨 Space（agent-b 属 space-b，账号绑 space-a 无授权）
    d = svc.authorize(aid, agent_id="agent-b", tool_id="search",
                      space_id="space-b", principal="hughes")
    assert not d["allowed"] and d["level"] == "space"
    # L2 授权给 space-b 但上限只读：写拒绝、读放行（员工须属 space-b）
    svc.set_space_grant(aid, space_id="space-b", company_id="comp-b",
                        max_access="read")
    svc.set_tool_grant(aid, agent_id="agent-b", tool_id="search",
                       access="write", policy="allow")
    assert svc.authorize(aid, agent_id="agent-b", tool_id="search",
                         space_id="space-b",
                         principal="hughes")["allowed"]
    d = svc.authorize(aid, agent_id="agent-b", tool_id="search",
                      operation="write", space_id="space-b",
                      principal="hughes")
    assert not d["allowed"] and d["level"] == "space"
    # 员工不属该 Space
    d = svc.authorize(aid, agent_id="agent-a", tool_id="search",
                      space_id="space-b", principal="hughes")
    assert not d["allowed"] and d["level"] == "space"
    # Space 授权停用
    svc.set_space_grant(aid, space_id="space-b", company_id="comp-b",
                        max_access="write", enabled=False)
    d = svc.authorize(aid, agent_id="agent-b", tool_id="search",
                      space_id="space-b", principal="hughes")
    assert not d["allowed"] and d["level"] == "space"


def test_permission_center_stacking_and_approval(svc):
    stub = StubPermission(allowed=True)
    svc._permission_service = stub
    a = _connected(svc, key="k2")
    svc.set_tool_grant(a["account_id"], agent_id="agent-a",
                       tool_id="search", access="write",
                       policy="ask_each_time")
    d = svc.authorize(a["account_id"], agent_id="agent-a",
                      tool_id="search", operation="write",
                      space_id="space-a", principal="hughes",
                      create_approval=True)
    assert d["requires_approval"] and not d["allowed"]
    assert d["approval_request"]["request_id"] == "req-1"
    assert stub.requests and stub.requests[0]["space_id"] == "space-a"
    # 权限中心拒绝叠加
    stub.allowed = False
    svc.set_tool_grant(a["account_id"], agent_id="agent-a",
                       tool_id="search", access="write", policy="allow")
    d = svc.authorize(a["account_id"], agent_id="agent-a",
                      tool_id="search", space_id="space-a",
                      principal="hughes")
    assert not d["allowed"] and d["level"] == "permission_center"


def test_multi_company_space_isolation(svc):
    a = _connected(svc, label="甲公司", key="ka", space="space-a")
    b = _connected(svc, label="乙公司", key="kb", space="space-b")
    in_a = svc.list_accounts(space_id="space-a")
    in_b = svc.list_accounts(space_id="space-b")
    assert [x["account_id"] for x in in_a] == [a["account_id"]]
    assert [x["account_id"] for x in in_b] == [b["account_id"]]
    # company/space 配对不一致拒绝
    with pytest.raises(Exception):
        svc.create_account("notion", label="错配",
                           owner_principal="hughes", space_id="space-a",
                           company_id="comp-b")
    # 不存在的 Space 拒绝、零落库
    before = len(svc.list_accounts())
    with pytest.raises(LookupError):
        svc.create_account("notion", label="假空间",
                           owner_principal="hughes", space_id="nope")
    assert len(svc.list_accounts()) == before


def test_health_exception_center(svc):
    a = _connected(svc, label="甲", key="k1")
    b = _connected(svc, label="乙", key="k2")
    svc.health_check(a["account_id"],
                     probe=lambda acc, raw: (False, "down", "probe_failed"))
    center = svc.exception_center()
    assert center["needs_attention"] == 1
    assert center["open_incident_count"] == 1
    assert center["status_counts"]["degraded"] == 1
    assert center["status_counts"]["connected"] == 1
    incident = center["open_incidents"][0]
    acked = svc.ack_incident(incident["id"], actor="hughes")
    assert acked["status"] == "acknowledged"
    # 上游 probe 恢复自动关单（本地检查不关单不升格）
    svc.health_check(a["account_id"],
                     probe=lambda acc, raw: (True, "upstream_ok", ""))
    assert svc.exception_center()["open_incident_count"] == 0
    # degraded 只读放行、写拒绝
    svc.health_check(b["account_id"],
                     probe=lambda acc, raw: (False, "down", "probe_failed"))
    svc.set_tool_grant(b["account_id"], agent_id="agent-a",
                       tool_id="search", access="write", policy="allow")
    assert svc.authorize(b["account_id"], agent_id="agent-a",
                         tool_id="search", space_id="space-a",
                         principal="hughes")["allowed"]
    assert not svc.authorize(b["account_id"], agent_id="agent-a",
                             tool_id="search", operation="write",
                             space_id="space-a",
                             principal="hughes")["allowed"]


def test_restart_persistence(svc, tmp_path):
    a = _connected(svc, key="persist-key")
    svc.revoke_account(a["account_id"], actor="hughes")
    center2 = ConnectionCenter(path=svc.path,
                               vault=InMemoryCredentialVault())
    svc2 = ConnectAppsService(center2, space_validator=_space_validator,
                              agent_in_space=lambda x, s: True,
                              upstream_verifier=lambda sid, k: True)
    assert svc2.get_account(a["account_id"])["status"] == "revoked"
    b = svc2.create_account("notion", label="重启后",
                            owner_principal="hughes", space_id="space-a")
    with pytest.raises(RevokedCredentialError):
        svc2.connect_api_key(b["account_id"], api_key="persist-key")
    actions = [x["action"] for x in svc2.audit_log(a["account_id"])]
    assert "revoked" in actions


def test_gateway_endpoints(svc, monkeypatch):
    from src.gateway import connect_apps as gw
    gw.set_service(svc)
    monkeypatch.setattr(gw, "effective_space_scope", lambda ctx, space_id: space_id)
    app = FastAPI()
    app.include_router(gw.router)
    app.include_router(gw.callback_router)
    root = SimpleNamespace(principal="hughes", is_root=True,
                           subtree=("hughes",))
    member = SimpleNamespace(principal="member-1", is_root=False,
                             subtree=("member-1",))
    state = {"ctx": root}
    app.dependency_overrides[gw.require_account_principal] = \
        lambda: state["ctx"]
    app.dependency_overrides[gw.require_write_account_principal] = \
        lambda: state["ctx"]
    client = TestClient(app)
    try:
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "notion", "label": "网关账号",
            "space_id": "space-a", "company_id": "comp-a"})
        assert r.status_code == 200, r.text
        aid = r.json()["account_id"]
        r = client.post(f"/v1/connect-apps/accounts/{aid}/connect-api-key",
                        json={"api_key": "gw-secret-key"})
        assert r.status_code == 200 and r.json()["status"] == "connected"
        assert "gw-secret-key" not in r.text
        r = client.put(f"/v1/connect-apps/accounts/{aid}/tool-grants",
                       json={"agent_id": "agent-a", "tool_id": "search",
                             "access": "read", "policy": "allow"})
        assert r.status_code == 200, r.text
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "agent-a", "tool_id": "search",
                              "operation": "read", "space_id": "space-a"})
        assert r.status_code == 200 and r.json()["allowed"] is True
        assert "gw-secret-key" not in r.text  # 员工不读 Token
        r = client.get("/v1/connect-apps/summary")
        assert r.json()["status_counts"]["connected"] == 1
        assert len(r.json()["statuses"]) == 9
        r = client.get("/v1/connect-apps/exceptions")
        assert r.json()["needs_attention"] == 0
        # 成员：他人账号 404、建全局条目 403
        state["ctx"] = member
        assert client.get(
            f"/v1/connect-apps/accounts/{aid}").status_code == 404
        r = client.post("/v1/connect-apps/accounts",
                        json={"service_id": "notion", "label": "x"})
        assert r.status_code == 403
        # 撤销后旧凭证经网关重连被拒
        state["ctx"] = root
        r = client.post(f"/v1/connect-apps/accounts/{aid}/revoke")
        assert r.json()["status"] == "revoked"
        r = client.post(f"/v1/connect-apps/accounts/{aid}/connect-api-key",
                        json={"api_key": "gw-secret-key"})
        assert r.status_code == 403
        assert r.json()["detail"]["code"] == \
            "revoked_credential_rejected"
    finally:
        gw.set_service(None)
