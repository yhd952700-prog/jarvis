"""P1 假 connected 三处回归（M2/C1/C2，2026-12-18 审计）。

M2 Provider：PATCH 不能手动设 connected；换 Key/改配置旧
connected 失效回未验证，真实测试成功才 connected。
C1 Connect Apps：任意非空 Key 不再 connected——无上游验证能力
标已保存待验证，真验通过才 connected；本地健康检查不升格，
upstream probe 成功才升格。
C2 聚合：env 已配置报 configured_unverified、MCP enabled 报
enabled_unverified，未探活不报 connected。
"""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.integrations.connect_apps import (
    UPSTREAM_VERIFIABLE_SERVICES, ConnectAppsService,
    verify_api_key_upstream,
)
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault, aggregate_statuses,
)
from src.model_hub.service import ModelHubService, ValidationError
from src.security.secret_store import InMemorySecretStore


# ---------------------------------------------------------------- M2
@pytest.fixture()
def mh(tmp_path):
    svc = ModelHubService(db_path=str(tmp_path / "mh.db"),
                          secret_store=InMemorySecretStore())
    yield svc
    svc.close()


def _connected_provider(mh):
    p = mh.create_provider(display_name="P", adapter_type="openai",
                           base_url="https://api.example.com/v1",
                           api_key="key-1")
    assert p["status"] == "not_connected"
    assert p["status_label"] == "未验证" and p["verified"] is False
    mh.set_provider_status(p["provider_id"], "connected", verified=True)
    return p["provider_id"]


def test_m2_connected_requires_verification(mh):
    pid = _connected_provider(mh)
    with pytest.raises(ValidationError):
        mh.set_provider_status(pid, "connected")  # 无验证证据拒绝


def test_m2_config_change_invalidates_connected(mh):
    pid = _connected_provider(mh)
    # 只改展示名不失效
    out = mh.update_provider(pid, {"display_name": "P2"})
    assert out["status"] == "connected"
    # 改 base_url 失效回未验证
    out = mh.update_provider(pid, {"base_url": "https://other.example/v1"})
    assert out["status"] == "not_connected"
    assert out["status_label"] == "未验证" and out["verified"] is False
    # 同值写入不算变更（真测后同值保存不误杀）
    mh.set_provider_status(pid, "connected", verified=True)
    out = mh.update_provider(pid, {"base_url": "https://other.example/v1"})
    assert out["status"] == "connected"


def test_m2_credential_change_invalidates_connected(mh):
    pid = _connected_provider(mh)
    account = mh.list_accounts(pid)[0]
    mh.set_credential(account["account_id"], "key-2")
    assert mh.get_provider(pid)["status"] == "not_connected"
    mh.set_provider_status(pid, "connected", verified=True)
    mh.clear_credential(account["account_id"])
    assert mh.get_provider(pid)["status"] == "not_connected"


def test_m2_patch_cannot_set_connected(mh):
    from src.gateway import model_hub_api
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal)
    pid = _connected_provider(mh)
    model_hub_api._service = mh
    app = FastAPI()
    app.include_router(model_hub_api.router)
    app.dependency_overrides[require_account_principal] = \
        lambda: AccountContext(principal="alice",
                               node=_standalone_node("alice"),
                               subtree=("alice",), standalone=True)
    try:
        client = TestClient(app)
        r = client.patch(f"/api/v2/model-hub/providers/{pid}",
                         json={"status": "connected",
                               "display_name": "不该落库"})
        assert r.status_code == 400, r.text
        got = client.get(f"/api/v2/model-hub/providers/{pid}").json()
        assert got["display_name"] == "P"  # 零落库
        # 停用与回未验证可手动；回未验证后不能手动直达 connected
        r = client.patch(f"/api/v2/model-hub/providers/{pid}",
                         json={"status": "disabled"})
        assert r.status_code == 200 and r.json()["status"] == "disabled"
        r = client.patch(f"/api/v2/model-hub/providers/{pid}",
                         json={"status": "not_connected"})
        assert r.status_code == 200
        assert r.json()["status"] == "not_connected"
        r = client.patch(f"/api/v2/model-hub/providers/{pid}",
                         json={"status": "connected"})
        assert r.status_code == 400
        # PATCH 换 Key 使 connected 失效
        mh.set_provider_status(pid, "connected", verified=True)
        r = client.patch(f"/api/v2/model-hub/providers/{pid}",
                         json={"api_key": "key-9"})
        assert r.status_code == 200
        assert r.json()["status"] == "not_connected"
    finally:
        model_hub_api._service = None


# ---------------------------------------------------------------- C1
def _apps(tmp_path, verifier):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    return ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda a, s: True, upstream_verifier=verifier)


def test_c1_unverifiable_key_saved_unverified(tmp_path):
    svc = _apps(tmp_path, lambda sid, key: None)
    acct = svc.create_account("wordpress", label="wp",
                              owner_principal="hughes")
    out = svc.connect_api_key(acct["account_id"], api_key="anything")
    assert out["status"] == "saved_unverified"
    assert out["status_label"] == "已保存待验证"
    assert out["verified"] is False
    assert out["upstream_verifiable"] is False
    # 未验证不可被工具调用
    decision = svc.authorize(acct["account_id"], agent_id="a",
                             tool_id="t", principal="hughes")
    assert decision["allowed"] is False
    # 本地健康检查 ok 不升 connected，口径区分 local/upstream
    health = svc.health_check(acct["account_id"])
    assert health["status"] == "saved_unverified"
    assert health["health"]["scope"] == "local"
    assert health["health"]["upstream_checked"] is False
    assert health["health"]["local_ok"] is True
    # probe 无法确认（None）同样不升格不降级
    health = svc.health_check(acct["account_id"],
                              probe=lambda a, raw: None)
    assert health["status"] == "saved_unverified"
    assert health["health"]["scope"] == "local"
    # upstream probe 成功才 connected
    health = svc.health_check(
        acct["account_id"], probe=lambda a, raw: (True, "ok", ""))
    assert health["status"] == "connected"
    assert health["health"]["scope"] == "upstream"
    assert health["verified"] is True


def test_c1_verified_and_rejected_keys(tmp_path):
    svc = _apps(tmp_path, lambda sid, key: key == "good")
    a = svc.create_account("notion", label="n", owner_principal="hughes")
    out = svc.connect_api_key(a["account_id"], api_key="good")
    assert out["status"] == "connected" and out["verified"] is True
    b = svc.create_account("notion", label="n2", owner_principal="hughes")
    with pytest.raises(ValueError):
        svc.connect_api_key(b["account_id"], api_key="bad")
    assert svc.get_account(b["account_id"])["status"] == "invalid"


def test_c1_no_upstream_capability_listed():
    # 无单 Key 上游验证能力的服务如实不在可验证清单
    for sid in ("wordpress", "whatsapp"):
        assert sid not in UPSTREAM_VERIFIABLE_SERVICES
        assert verify_api_key_upstream(sid, "k") is None  # 不碰网
    assert verify_api_key_upstream("unknown-app", "k") is None


def test_c1_disable_restore_keeps_unverified(tmp_path):
    svc = _apps(tmp_path, lambda sid, key: None)
    acct = svc.create_account("notion", label="n",
                              owner_principal="hughes")
    svc.connect_api_key(acct["account_id"], api_key="k")
    assert svc.set_disabled(acct["account_id"], True)["status"] == \
        "disabled"
    out = svc.set_disabled(acct["account_id"], False)
    assert out["status"] == "saved_unverified"  # 不借恢复升格


def test_c1_legacy_slack_wordpress_unverified(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    entry = center.connect_slack(
        bot_token="xoxb-fake", signing_secret="s",
        validator=lambda token: None)
    assert entry["status"] == "saved_unverified"
    assert entry["status_label"] == "已保存待验证"
    assert entry["verified"] is False
    with pytest.raises(ValueError):
        center.connect_slack(bot_token="xoxb-fake", signing_secret="s",
                             validator=lambda token: False)
    entry = center.connect_wordpress(
        site_url="https://example.com", username="admin",
        app_password="pw", validator=lambda u, n, p: None)
    assert entry["status"] == "saved_unverified"
    entry = center.connect_wordpress(
        site_url="https://example.com", username="admin",
        app_password="pw", validator=lambda u, n, p: True)
    assert entry["status"] == "connected" and entry["verified"] is True


# ---------------------------------------------------------------- C2
def test_c2_aggregate_configured_enabled_unverified(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    center.upsert_connected("github", scopes=[],
                            credential_ref="connctr/github",
                            visible_bots=[])
    mcp = tmp_path / "servers.json"
    mcp.write_text(json.dumps({"servers": [
        {"name": "on", "enabled": True},
        {"name": "off", "enabled": False}]}), encoding="utf-8")
    agg = {a["service_id"]: a for a in aggregate_statuses(
        center, mcp_path=str(mcp),
        legacy=[{"platform": "gmail", "configured": True,
                 "status": "configured"},
                {"platform": "slack", "configured": False,
                 "status": "not_configured"}])}
    # env 已配置 != connected
    assert agg["gmail"]["status"] == "configured_unverified"
    assert agg["gmail"]["status_label"] == "已配置未验证"
    assert agg["gmail"]["verified"] is False
    assert agg["slack"]["status"] == "not_connected"
    # MCP enabled != connected
    assert agg["mcp:on"]["status"] == "enabled_unverified"
    assert agg["mcp:on"]["status_label"] == "已启用未验证"
    assert agg["mcp:on"]["verified"] is False
    assert agg["mcp:off"]["status"] == "not_connected"
    # 中心真连接条目仍 connected
    assert agg["github"]["status"] == "connected"
    assert agg["github"]["verified"] is True
