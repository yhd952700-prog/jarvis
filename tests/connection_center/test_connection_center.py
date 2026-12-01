"""S3-3 CONNCTR 子集测试：连接中心数据面 + stub OAuth 全链 + 技能包立项。"""
import json
import os
import pathlib

import pytest

from src.integrations.connection_center import (
    BotNotVisibleError, ConnectionCenter, InMemoryCredentialVault,
    OAuthStateError, aggregate_statuses, vault_id_for,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())


def _stub_exchange(payload):
    assert payload["code"] == "stub-code"
    return {"access_token": "stub-access-token", "refresh_token": "stub-refresh", "scope": "repo read:org", "token_type": "bearer"}


def test_oauth_full_chain_stub(center, monkeypatch):
    monkeypatch.setenv("LIUHAO_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    start = center.begin_oauth("github", redirect_uri="http://127.0.0.1:8765/v1/connection-center/oauth/callback/github")
    assert "github.com/login/oauth/authorize" in start["authorize_url"]
    assert start["state"] in start["authorize_url"]
    entry = center.handle_oauth_callback("github", code="stub-code", state=start["state"], token_exchange=_stub_exchange, visible_bots=["bot-a"])
    assert entry["status"] == "connected"
    assert entry["credential_ref"] == "connctr/github"
    assert entry["connected_at"]
    assert entry["scopes"] == ["repo", "read:org"]
    # DB 里永不见明文
    raw = pathlib.Path(center.path).read_bytes()
    assert b"stub-access-token" not in raw and b"stub-refresh" not in raw
    # Bot 可见性：名单内通过并更新 last_used；名单外 fail-closed
    ok = center.assert_bot_can_use("github", "bot-a")
    assert ok["last_used"]
    assert "stub-access-token" in (center.credential_for_bot("github", "bot-a") or "")
    with pytest.raises(BotNotVisibleError):
        center.assert_bot_can_use("github", "bot-b")
    with pytest.raises(BotNotVisibleError):
        center.credential_for_bot("github", "bot-b")
    # 撤销：删凭据 + 置失效 + 审计
    revoked = center.revoke("github", actor="owner")
    assert revoked["status"] == "invalid" and revoked["credential_ref"] is None
    assert center.vault.get("connctr/github") is None
    actions = [a["action"] for a in center.audit_log("github")]
    assert "connected" in actions and "revoked" in actions
    with pytest.raises(BotNotVisibleError):
        center.assert_bot_can_use("github", "bot-a")


def test_oauth_state_fail_closed(center, monkeypatch):
    monkeypatch.setenv("LIUHAO_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    center.begin_oauth("github", redirect_uri="http://127.0.0.1/cb")
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback("github", code="stub-code", state="bogus", token_exchange=_stub_exchange)
    assert center.get("github") is None


def test_empty_whitelist_fail_closed(center):
    center.upsert_connected("github", scopes=[], credential_ref="connctr/github", visible_bots=[])
    with pytest.raises(BotNotVisibleError):
        center.assert_bot_can_use("github", "any-bot")


def test_google_shares_single_vault_chain(center, monkeypatch):
    assert vault_id_for("google-drive") == "connctr/google"
    monkeypatch.setenv("LIUHAO_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    start = center.begin_oauth("google-drive", redirect_uri="http://127.0.0.1/cb")
    entry = center.handle_oauth_callback("google-drive", code="stub-code", state=start["state"], token_exchange=lambda p: {"access_token": "g-token", "scope": "https://www.googleapis.com/auth/drive.readonly"}, visible_bots=["bot-a"])
    assert entry["credential_ref"] == "connctr/google"


def test_wordpress_app_password(center):
    entry = center.connect_wordpress(site_url="https://example.com", username="admin", app_password="xxxx yyyy", visible_bots=["bot-a"], validator=lambda u, n, p: True)
    assert entry["status"] == "connected" and entry["auth_method"] == "application_password"
    assert b"xxxx" not in pathlib.Path(center.path).read_bytes()
    with pytest.raises(ValueError):
        center.connect_wordpress(site_url="https://example.com", username="admin", app_password="bad", validator=lambda u, n, p: False)


def test_aggregate_readonly(center, tmp_path):
    mcp = tmp_path / "servers.json"
    mcp.write_text(json.dumps({"servers": [{"name": "demo", "enabled": True}]}), encoding="utf-8")
    center.upsert_connected("github", scopes=[], credential_ref="connctr/github", visible_bots=[])
    agg = aggregate_statuses(center, mcp_path=str(mcp), legacy=[{"platform": "gmail", "configured": False, "status": "not_configured"}])
    sources = {a["service_id"]: a["source"] for a in agg}
    assert sources["github"] == "connection_center"
    assert sources["mcp:demo"] == "mcp_servers_json"
    assert sources["gmail"] == "integrations"


def test_skill_package_manifests_parse():
    from src.gateway.skill_import import parse_upload
    for name in ("connctr-github", "connctr-google-drive", "connctr-wordpress"):
        text = (ROOT / "skill_packages" / name / "manifest.json").read_text(encoding="utf-8")
        spec = parse_upload("manifest.json", text)
        assert spec.name == name and spec.permissions and spec.capabilities
        conn = spec.metadata["connection"]
        assert conn["password_collected"] is False
        assert conn["credential_ref"].startswith("connctr/")
        assert spec.metadata["approval"]["on_revoke"].startswith("POST /v1/connection-center/")


def test_gateway_router_endpoints(center, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.gateway import connection_center as gw
    from src.gateway.account_context import (
        require_account_principal,
        require_write_account_principal,
    )

    class Ctx:
        principal = "owner"

    gw.set_center(center)
    app = FastAPI()
    app.include_router(gw.router)
    app.dependency_overrides[require_account_principal] = lambda: Ctx()
    # R5-1：revoke / visible-bots 改走写角色门（require_write_account_principal），
    # 否则真实依赖会要求 bearer token 而返回 401。
    app.dependency_overrides[require_write_account_principal] = lambda: Ctx()
    monkeypatch.setenv("LIUHAO_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    try:
        with TestClient(app) as client:
            r = client.post("/v1/connection-center/wordpress/connect", json={"site_url": "https://example.com", "username": "admin", "app_password": "pw", "visible_bots": ["bot-a"]})
            assert r.status_code == 200 and r.json()["status"] == "connected"
            assert "pw" not in r.text
            r = client.get("/v1/connection-center")
            assert r.status_code == 200 and any(c["service_id"] == "wordpress" for c in r.json()["center"])
            r = client.post("/v1/connection-center/wordpress/revoke")
            assert r.status_code == 200 and r.json()["status"] == "invalid"
            r = client.get("/v1/connection-center/nope")
            assert r.status_code == 404
    finally:
        gw.set_center(None)
