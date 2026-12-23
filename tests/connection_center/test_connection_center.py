"""连接引擎子集测试：引擎数据面 + stub OAuth 全链 + 技能包立项。
旧 /v1/connection-center HTTP 面已删，网关部分走 connect-apps 账号面。"""
import json
import os
import pathlib

import pytest

from src.integrations.connection_center import (
    BotNotVisibleError, ConnectionCenter, InMemoryCredentialVault,
    OAuthStateError, vault_id_for,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())


def _stub_exchange(payload):
    assert payload["code"] == "stub-code"
    return {"access_token": "stub-access-token", "refresh_token": "stub-refresh", "scope": "repo read:org", "token_type": "bearer"}


def test_oauth_full_chain_stub(center, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    start = center.begin_oauth("github", redirect_uri="http://127.0.0.1:8765/v1/connect-apps/oauth/callback/github")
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
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "stub-client")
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
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    start = center.begin_oauth("google-drive", redirect_uri="http://127.0.0.1/cb")
    entry = center.handle_oauth_callback("google-drive", code="stub-code", state=start["state"], token_exchange=lambda p: {"access_token": "g-token", "scope": "https://www.googleapis.com/auth/drive.readonly"}, visible_bots=["bot-a"])
    assert entry["credential_ref"] == "connctr/google"


def test_wordpress_app_password(center):
    entry = center.connect_wordpress(site_url="https://example.com", username="admin", app_password="xxxx yyyy", visible_bots=["bot-a"], validator=lambda u, n, p: True)
    assert entry["status"] == "connected" and entry["auth_method"] == "application_password"
    assert b"xxxx" not in pathlib.Path(center.path).read_bytes()
    with pytest.raises(ValueError):
        center.connect_wordpress(site_url="https://example.com", username="admin", app_password="bad", validator=lambda u, n, p: False)


def test_account_list_readonly(center):
    # 旧聚合投影已删；账号面列表只读且不冒充未连接服务。
    from src.integrations.connect_apps import ConnectAppsService
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    assert svc.list_accounts(is_root=True) == []
    account = svc.create_account(
        "github", label="gh", owner_principal="hughes")
    svc.connect_api_key(account["account_id"], api_key="<redacted>",
                        actor="hughes")
    rows = svc.list_accounts(is_root=True)
    assert [r["service_id"] for r in rows] == ["github"]
    assert rows[0]["status"] == "connected"


def test_skill_package_manifests_parse():
    from src.gateway.skill_import import parse_upload
    for name in ("connctr-github", "connctr-google-drive", "connctr-wordpress"):
        text = (ROOT / "skill_packages" / name / "manifest.json").read_text(encoding="utf-8")
        spec = parse_upload("manifest.json", text)
        assert spec.name == name and spec.permissions and spec.capabilities
        conn = spec.metadata["connection"]
        assert conn["password_collected"] is False
        assert conn["credential_ref"].startswith("connctr/")
        assert spec.metadata["approval"]["on_revoke"].startswith("POST /v1/connect-apps/accounts/")


def test_gateway_router_endpoints(center, monkeypatch):
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.gateway import connect_apps as gw
    from src.integrations.connect_apps import ConnectAppsService

    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    gw.set_service(svc)
    gw.set_center(center)
    app = FastAPI()
    app.include_router(gw.router)
    ctx = SimpleNamespace(principal="owner", is_root=True,
                          subtree=("owner",))
    app.dependency_overrides[gw.require_account_principal] = lambda: ctx
    app.dependency_overrides[gw.require_write_account_principal] = \
        lambda: ctx
    import src.integrations.connection_center as _cc_mod
    monkeypatch.setattr(_cc_mod, "_default_wordpress_validator",
                        lambda u, n, p: True)
    try:
        with TestClient(app) as client:
            r = client.post("/v1/connect-apps/accounts", json={
                "service_id": "wordpress", "label": "wp"})
            assert r.status_code == 200, r.text
            aid = r.json()["account_id"]
            r = client.post(
                f"/v1/connect-apps/accounts/{aid}/connect-wordpress",
                json={"site_url": "https://example.com",
                      "username": "admin", "app_password": "pw"})
            assert r.status_code == 200 and r.json()["status"] == "connected"
            assert "pw" not in r.text
            r = client.get("/v1/connect-apps/accounts")
            assert r.status_code == 200 and any(
                c["service_id"] == "wordpress"
                for c in r.json()["accounts"])
            r = client.post(f"/v1/connect-apps/accounts/{aid}/revoke")
            assert r.status_code == 200 and r.json()["status"] == "revoked"
            r = client.get("/v1/connect-apps/accounts/nope")
            assert r.status_code == 404
            # 旧面已删
            assert client.get("/v1/connection-center").status_code == 404
    finally:
        gw.set_service(None)
        gw.set_center(None)


# ---- Gmail OAuth + refresh（Step 1 加建） ----

import time
import urllib.parse

from src.integrations.connection_center import TokenRefreshError


def _gmail_exchange(payload):
    assert payload["grant_type"] == "authorization_code"
    return {"access_token": "gmail-access-1", "refresh_token": "gmail-refresh-1", "expires_in": 3600, "scope": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send", "token_type": "bearer"}


def _connect_gmail(center, monkeypatch):
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-secret")
    start = center.begin_oauth("gmail", redirect_uri="http://127.0.0.1/cb")
    return center.handle_oauth_callback("gmail", code="stub-code", state=start["state"], token_exchange=_gmail_exchange)


def test_gmail_callback_stores_refresh_and_expiry(center, monkeypatch):
    entry = _connect_gmail(center, monkeypatch)
    assert entry["status"] == "connected"
    assert entry["credential_ref"] == "connctr/gmail"
    assert entry["scopes"] == ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"]
    stored = json.loads(center.vault.get("connctr/gmail"))
    assert stored["access_token"] == "gmail-access-1"
    assert stored["refresh_token"] == "gmail-refresh-1"
    assert stored["expires_at"] > time.time()
    raw = pathlib.Path(center.path).read_bytes()
    assert b"gmail-access-1" not in raw and b"gmail-refresh-1" not in raw


def test_begin_oauth_prompt_consent_only_google(center, monkeypatch):
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    g = center.begin_oauth("gmail", redirect_uri="http://127.0.0.1/cb")
    g_url = urllib.parse.unquote(g["authorize_url"])
    assert "prompt=consent" in g_url and "access_type=offline" in g_url
    assert "https://www.googleapis.com/auth/gmail.readonly" in g_url
    assert "https://www.googleapis.com/auth/gmail.send" in g_url
    d = center.begin_oauth("google-drive", redirect_uri="http://127.0.0.1/cb")
    assert "prompt=consent" in urllib.parse.unquote(d["authorize_url"])
    gh = center.begin_oauth("github", redirect_uri="http://127.0.0.1/cb")
    assert "prompt=consent" not in gh["authorize_url"]


def test_valid_access_token_fresh_no_exchange(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    calls = []
    token = center.valid_access_token("gmail", token_exchange=lambda p: calls.append(p) or {"access_token": "should-not-be-used"})
    assert token == "gmail-access-1"
    assert calls == []


def test_valid_access_token_refresh_keeps_old_refresh(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    stored = json.loads(center.vault.get("connctr/gmail"))
    stored["expires_at"] = time.time() - 10
    center.vault.set("connctr/gmail", json.dumps(stored))

    def fake_refresh(payload):
        assert payload["grant_type"] == "refresh_token"
        assert payload["refresh_token"] == "gmail-refresh-1"
        assert payload["client_id"] == "stub-g"
        return {"access_token": "gmail-access-2", "expires_in": 3600, "token_type": "bearer"}

    assert center.valid_access_token("gmail", token_exchange=fake_refresh) == "gmail-access-2"
    new_stored = json.loads(center.vault.get("connctr/gmail"))
    assert new_stored["access_token"] == "gmail-access-2"
    assert new_stored["refresh_token"] == "gmail-refresh-1"
    assert new_stored["expires_at"] > time.time()


def test_valid_access_token_refresh_failure_marks_invalid(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    stored = json.loads(center.vault.get("connctr/gmail"))
    stored["expires_at"] = time.time() - 10
    center.vault.set("connctr/gmail", json.dumps(stored))

    def failing_refresh(payload):
        raise RuntimeError("upstream down")

    with pytest.raises(TokenRefreshError):
        center.valid_access_token("gmail", token_exchange=failing_refresh)
    assert center.get("gmail")["status"] == "invalid"
    assert "refresh_failed" in [a["action"] for a in center.audit_log("gmail")]
    with pytest.raises(TokenRefreshError):
        center.valid_access_token("gmail", token_exchange=failing_refresh)


def test_valid_access_token_legacy_no_refresh_token_invalid(center, monkeypatch):
    center.vault.set("connctr/gmail", json.dumps({"access_token": "legacy-access"}))
    center.upsert_connected("gmail", scopes=["https://www.googleapis.com/auth/gmail.readonly"], credential_ref="connctr/gmail")
    calls = []
    with pytest.raises(TokenRefreshError):
        center.valid_access_token("gmail", token_exchange=lambda p: calls.append(p) or {"access_token": "x"})
    assert calls == []
    assert center.get("gmail")["status"] == "invalid"


def test_owner_access_token_audits(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    token = center.owner_access_token("gmail", actor="owner")
    assert token == "gmail-access-1"
    rows = center.audit_log("gmail")
    assert ("owner_token_used", "owner") in [(a["action"], a["actor"]) for a in rows]
    for a in rows:
        assert "gmail-access-1" not in a["detail"] and "gmail-refresh-1" not in a["detail"]


def test_owner_access_token_not_connected_raises(center):
    with pytest.raises(TokenRefreshError):
        center.owner_access_token("gmail")


def test_gateway_gmail_oauth_start_and_callback(center, monkeypatch):
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.gateway import connect_apps as gw
    from src.integrations.connect_apps import ConnectAppsService

    svc = ConnectAppsService(center)
    gw.set_service(svc)
    gw.set_center(center)
    app = FastAPI()
    app.include_router(gw.router)
    # 回调走单独的小路由（不挂 _require_human），与 main.py 挂载一致。
    app.include_router(gw.callback_router)
    ctx = SimpleNamespace(principal="owner", is_root=True,
                          subtree=("owner",))
    app.dependency_overrides[gw.require_account_principal] = lambda: ctx
    app.dependency_overrides[gw.require_write_account_principal] = \
        lambda: ctx
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-secret")
    monkeypatch.setattr(ConnectionCenter, "_default_token_exchange", staticmethod(lambda url, payload: {"access_token": "gmail-access-1", "refresh_token": "gmail-refresh-1", "expires_in": 3600, "scope": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send"}))
    try:
        with TestClient(app) as client:
            r = client.post("/v1/connect-apps/accounts", json={
                "service_id": "gmail", "label": "gmail"})
            assert r.status_code == 200, r.text
            aid = r.json()["account_id"]
            r = client.post(
                f"/v1/connect-apps/accounts/{aid}/oauth/start",
                json={"redirect_uri": "http://127.0.0.1:8765/v1/connect-apps/oauth/callback/gmail"})
            assert r.status_code == 200, r.text
            url = urllib.parse.unquote(r.json()["authorize_url"])
            assert "prompt=consent" in url and "access_type=offline" in url
            assert "https://www.googleapis.com/auth/gmail.readonly" in url
            assert "https://www.googleapis.com/auth/gmail.send" in url
            r = client.get("/v1/connect-apps/oauth/callback/gmail", params={"code": "stub-code", "state": r.json()["state"]})
            assert r.status_code == 200 and r.json()["status"] == "connected"
            r = client.get("/v1/connect-apps/accounts")
            gmail = [c for c in r.json()["accounts"]
                     if c["service_id"] == "gmail"]
            assert gmail and gmail[0]["status"] == "connected"
    finally:
        gw.set_service(None)
        gw.set_center(None)
