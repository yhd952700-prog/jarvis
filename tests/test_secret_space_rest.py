"""Secret 空间归属剩余三面（secret-space-rest）回归。

OAuth 建号（Model Hub + 连接中心）、连接中心凭证、登录口令 store
绑 space/company/agent；旧无归属 global_legacy 标注不冒充隔离；
跨 Space 不可见不可用；迁移备份+幂等；canary 明文零回显。
"""
from __future__ import annotations

import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import auth as auth_mod
from src.gateway import connection_center as gcc
from src.gateway import model_hub_api
from src.integrations.connection_center import (
    BotNotVisibleError, ConnectionCenter, ConnectionOtherSpaceError,
    InMemoryCredentialVault, OAuthStateError, aggregate_statuses,
)
from src.model_hub.service import ModelHubService
from src.model_hub.store import ModelHubStore
from src.security.secret_store import InMemorySecretStore

CANARY = "canary-rest-secret-7c1"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}

@pytest.fixture(autouse=True)
def _seed_real_spaces(tmp_path, monkeypatch):
    """space-write-validate：归属写入校验 Space 真实存在，种真实
    co-a/space-a、co-b/space-b（owner alice）供本文件假 id 用例。"""
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid in (("co-a", "space-a"), ("co-b", "space-b")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, "alice", 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    st.bind_bot("bot-a", "co-a")
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    # agent-existence：bot-a 须为真实员工且在 space-a
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore
    WorkbenchStore(wb).create_bot("alice", {
        "id": "bot-a", "name": "A", "company_id": "co-a",
        "space_id": "space-a"})
    yield
    _reset_company_space_store()



def _override(app):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    ctx = lambda: AccountContext(  # noqa: E731
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


# ---------------------------------------------------------- model hub oauth
@pytest.fixture()
def mh_client(tmp_path, monkeypatch):
    svc = ModelHubService(store=ModelHubStore(str(tmp_path / "mh.db")),
                          secret_store=InMemorySecretStore(),
                          agent_exists=lambda a: True)
    model_hub_api._service = svc
    model_hub_api._pending_oauth.clear()

    def fake_exchange(**kw):
        kw["secret_store"].set(kw["secret_name"], json.dumps(
            {"access_token": CANARY, "refresh_token": CANARY + "-r"}))
        return {"has_refresh_token": True, "expires_at": 9999999999}

    monkeypatch.setattr(model_hub_api._oauth, "exchange_code", fake_exchange)
    monkeypatch.setattr(model_hub_api._oauth, "build_authorization_url",
                        lambda **kw: "https://example.invalid/authorize")
    app = FastAPI()
    app.include_router(model_hub_api.router)
    _override(app)
    yield TestClient(app, raise_server_exceptions=False), svc
    model_hub_api._service = None
    model_hub_api._pending_oauth.clear()
    svc.close()


def _mh_start(client, **kw):
    body = {"custom": {"name": "Fake", "authorization_url": "https://x/a",
                       "token_url": "https://x/t", "client_id": "c"},
            "client_id": "c", "redirect_uri": "http://127.0.0.1/cb"}
    body.update(kw)
    return client.post("/api/v2/model-hub/oauth/start", json=body)


def test_model_hub_oauth_binds_ownership_and_cross_space_denied(mh_client):
    client, svc = mh_client
    # company 无 space 假绑定拒绝
    bad = _mh_start(client, company_id="co-a")
    assert bad.status_code == 400
    assert bad.json()["detail"]["error"]["code"] == "bad_ownership"
    started = _mh_start(client, space_id="space-a", company_id="co-a",
                        agent_id="bot-a")
    assert started.status_code == 200, started.text
    assert started.json()["ownership"]["scope"] == "space"
    state = started.json()["state"]
    # callback 改绑拒绝（state 一次性消费，须重新发起）
    mismatch = client.post("/api/v2/model-hub/oauth/callback", json={
        "code": "x", "state": state, "space_id": "space-b"})
    assert mismatch.status_code == 400
    assert mismatch.json()["detail"]["error"]["code"] == "state_mismatch"
    started = _mh_start(client, space_id="space-a", company_id="co-a",
                        agent_id="bot-a")
    ok = client.post("/api/v2/model-hub/oauth/callback", json={
        "code": "x", "state": started.json()["state"],
        "space_id": "space-a", "company_id": "co-a", "agent_id": "bot-a"})
    assert ok.status_code == 200, ok.text
    assert CANARY not in ok.text
    provider = ok.json()["provider"]
    own = provider["accounts"][0]["ownership"]
    assert own == {"scope": "space", "space_id": "space-a",
                   "company_id": "co-a", "agent_id": "bot-a",
                   "isolated": True}
    pid = provider["provider_id"]
    ref = svc.credential_ref(provider["accounts"][0]["account_id"])
    assert svc.secret_store.get(ref, space_id="space-b") is None
    assert CANARY in (svc.secret_store.get(ref, space_id="space-a") or "")
    # 跨 Space 不可见不可用：列表/单查/刷新/测试/发现中性 404
    assert client.get("/api/v2/model-hub/providers",
                      params={"space_id": "space-b"}).json()["providers"] == []
    for method, url in [
            ("get", f"/api/v2/model-hub/providers/{pid}"),
            ("post", f"/api/v2/model-hub/providers/{pid}/oauth/refresh"),
            ("post", f"/api/v2/model-hub/providers/{pid}/test-connection"),
            ("post", f"/api/v2/model-hub/providers/{pid}/discover-models")]:
        r = getattr(client, method)(url, params={"space_id": "space-b"})
        assert r.status_code == 404, (url, r.text)
        assert CANARY not in r.text
    # 无归属 OAuth 建号 = global_legacy 标注
    started = _mh_start(client)
    assert started.json()["ownership"] == LEGACY
    ok2 = client.post("/api/v2/model-hub/oauth/callback", json={
        "code": "x", "state": started.json()["state"]})
    assert ok2.json()["provider"]["accounts"][0]["ownership"] == LEGACY


# ---------------------------------------------------------- connection center
@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"),
                            vault=InMemoryCredentialVault())


def test_connection_center_ownership_isolation(center, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "stub-client")
    # OAuth 发起绑归属，回调改绑拒绝
    start = center.begin_oauth("github", redirect_uri="http://127.0.0.1/cb",
                               space_id="space-a", company_id="co-a",
                               agent_id="bot-a")
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code="c", state=start["state"],
            token_exchange=lambda p: {"access_token": CANARY},
            space_id="space-b")
    start = center.begin_oauth("github", redirect_uri="http://127.0.0.1/cb",
                               space_id="space-a", company_id="co-a",
                               agent_id="bot-a")
    entry = center.handle_oauth_callback(
        "github", code="c", state=start["state"],
        token_exchange=lambda p: {"access_token": CANARY,
                                  "expires_in": 3600},
        visible_bots=["bot-a"])
    assert entry["ownership"]["space_id"] == "space-a"
    assert CANARY not in json.dumps(entry)
    # B14 单权威：归属只在 DB 行，vault 不双写 sidecar
    assert center.vault.get_ownership("connctr/github")["scope"] == "global_legacy"
    # legacy 条目
    legacy = center.connect_slack(bot_token="xoxb-" + CANARY,
                                  signing_secret=CANARY,
                                  visible_bots=["bot-a"],
                                  validator=lambda token: True)
    assert legacy["ownership"] == LEGACY
    # 跨 Space 不可见不可用；legacy 可见且标注
    assert center.get("github", space_id="space-b") is None
    assert center.get("github", space_id="") is None
    assert {e["service_id"] for e in center.list(space_id="space-b")} == {"slack"}
    agg = aggregate_statuses(center, space_id="space-b", legacy=[],
                             mcp_path="/nonexistent/servers.json")
    assert {e["service_id"] for e in agg} == {"slack"}
    with pytest.raises(BotNotVisibleError):
        center.credential_for_bot("github", "bot-a", space_id="space-b")
    assert CANARY in (center.credential_for_bot(
        "github", "bot-a", space_id="space-a") or "")
    with pytest.raises(Exception, match="未处于已连接"):
        center.owner_access_token("github", space_id="space-b")
    assert center.owner_access_token("github", space_id="space-a") == CANARY
    assert center.slack_credentials(space_id="space-b") is not None  # legacy
    # 跨 Space 改绑/可见名单/撤销零副作用
    for fn in (lambda: center.set_ownership(
                   "github", space_id="space-b", visible_space_id="space-b"),
               lambda: center.set_visible_bots("github", ["bot-b"],
                                               space_id="space-b"),
               lambda: center.revoke("github", space_id="space-b")):
        with pytest.raises(ConnectionOtherSpaceError):
            fn()
    assert center.get("github")["ownership"]["space_id"] == "space-a"
    assert center.vault.get("connctr/github") is not None
    # 重连不带归属保留；显式解绑回 legacy 且不删值；改绑幂等
    center.connect_notion(token=CANARY, validator=lambda t: True,
                          space_id="space-a")
    again = center.connect_notion(token=CANARY + "2",
                                  validator=lambda t: True)
    assert again["ownership"]["space_id"] == "space-a"
    center.set_ownership("notion", space_id="space-a")
    center.set_ownership("notion", space_id="space-a")
    unbound = center.set_ownership("notion", space_id=None)
    assert unbound["ownership"] == LEGACY
    assert center.vault.get("connctr/notion") is not None
    with pytest.raises(ValueError):
        center.connect_wordpress(site_url="https://x", username="u",
                                 app_password=CANARY, company_id="co-a",
                                 validator=lambda *a: True)


def test_connection_center_old_db_migration_backup_idempotent(tmp_path):
    db = tmp_path / "old-cc.db"
    conn = sqlite3.connect(db)
    conn.execute("""CREATE TABLE connections (
      service_id TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'not_connected',
      scopes TEXT NOT NULL DEFAULT '[]', credential_ref TEXT,
      visible_bots TEXT NOT NULL DEFAULT '[]', connected_at REAL,
      last_used REAL, display_name TEXT NOT NULL DEFAULT '',
      auth_method TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL,
      env_fallback_revoked INTEGER NOT NULL DEFAULT 0)""")
    conn.execute("INSERT INTO connections(service_id,status,credential_ref,"
                 "visible_bots,updated_at) VALUES('github','connected',"
                 "'connctr/github','[\"bot-a\"]',1)")
    conn.commit(); conn.close()
    center = ConnectionCenter(path=str(db), vault=InMemoryCredentialVault())
    entry = center.get("github")
    assert entry["ownership"] == LEGACY  # 旧行不冒充隔离、数据不删
    backup = tmp_path / "old-cc.db.pre-secret-space-rest.bak"
    assert backup.exists()
    cols = {r[1] for r in sqlite3.connect(backup).execute(
        "PRAGMA table_info(connections)")}
    assert "space_id" not in cols  # 备份为迁移前
    center2 = ConnectionCenter(path=str(db), vault=InMemoryCredentialVault())
    assert center2.get("github")["ownership"] == LEGACY  # 幂等重开


def test_connection_center_gateway_space_filter(center):
    center.connect_notion(token=CANARY, validator=lambda t: True,
                          space_id="space-a", company_id="co-a")
    gcc.set_center(center)
    try:
        app = FastAPI()
        app.include_router(gcc.router)
        _override(app)
        client = TestClient(app, raise_server_exceptions=False)
        listed = client.get("/v1/connection-center",
                            params={"space_id": "space-b"})
        assert listed.json()["center"] == [] and CANARY not in listed.text
        assert client.get("/v1/connection-center/notion",
                          params={"space_id": "space-b"}).status_code == 404
        got = client.get("/v1/connection-center/notion",
                         params={"space_id": "space-a"})
        assert got.json()["ownership"]["company_id"] == "co-a"
        assert CANARY not in got.text
        # 跨 Space 改绑/撤销 404 零副作用；本 Space 改绑成功
        assert client.put("/v1/connection-center/notion/ownership",
                          params={"visible_space_id": "space-b"},
                          json={"space_id": "space-b"}).status_code == 404
        assert client.post("/v1/connection-center/notion/revoke",
                           params={"space_id": "space-b"}).status_code == 404
        assert center.get("notion")["status"] == "connected"
        moved = client.put("/v1/connection-center/notion/ownership",
                           json={"space_id": "space-b"})
        assert moved.json()["ownership"]["space_id"] == "space-b"
        assert CANARY not in moved.text
    finally:
        gcc.set_center(None)


# ---------------------------------------------------------- login password
def test_auth_credential_ownership_lifecycle(tmp_path):
    path = tmp_path / "auth_secrets.json"
    store = auth_mod.SecretStore(str(path))
    # legacy 旧记录
    assert store.set_credential("legacy.user", CANARY, iterations=1000)
    assert auth_mod.describe_credential(
        store.credential_for("legacy.user"))["ownership"] == LEGACY
    assert store.credential_for("legacy.user", space_id="space-b") is not None
    # 绑定建号 + 备份（首次写归属前）+ 明文零回显
    assert store.set_credential("a.user", CANARY, iterations=1000,
                                space_id="space-a", company_id="co-a",
                                agent_id="bot-a")
    backup = tmp_path / "auth_secrets.json.pre-secret-space-rest.bak"
    assert backup.exists()
    assert "space-a" not in backup.read_text()
    meta = store.list_metadata(space_id="space-b")
    assert {m["principal"] for m in meta} == {"legacy.user"}
    assert CANARY not in json.dumps(store.list_metadata())
    assert "hash" not in json.dumps(store.list_metadata())
    assert store.credential_for("a.user", space_id="space-b") is None
    assert store.credential_for("a.user", space_id="") is None
    rec = store.credential_for("a.user", space_id="space-a")
    assert auth_mod.verify_credential(CANARY, rec)
    # 轮换保留归属；改绑幂等不改哈希；解绑不删口令
    assert store.set_credential("a.user", CANARY + "2", iterations=1000)
    assert store.credential_for("a.user", space_id="space-b") is None
    hash_before = store.credential_for("a.user")["hash"]
    assert store.set_ownership("a.user", {"space_id": "space-a",
                                          "company_id": "co-a",
                                          "agent_id": "bot-a"})
    assert store.set_ownership("a.user", {"space_id": "space-a",
                                          "company_id": "co-a",
                                          "agent_id": "bot-a"})
    assert store.credential_for("a.user")["hash"] == hash_before
    assert store.set_ownership("a.user", None)
    assert auth_mod.describe_credential(
        store.credential_for("a.user"))["ownership"] == LEGACY
    assert auth_mod.verify_credential(
        CANARY + "2", store.credential_for("a.user", space_id="space-b"))
    # 假绑定拒绝；导出按 Space 过滤；导入保留归属、损坏归属拒绝
    with pytest.raises(ValueError):
        store.set_credential("x.user", CANARY, iterations=1000,
                             company_id="co-a")
    store.set_ownership("a.user", {"space_id": "space-a"})
    exported = store.export_credentials(space_id="space-b")
    assert set(exported) == {"legacy.user"}
    store2 = auth_mod.SecretStore(str(tmp_path / "auth2.json"))
    assert store2.import_credentials(store.export_credentials()) == 2
    assert store2.credential_for("a.user", space_id="space-b") is None
    with pytest.raises(ValueError):
        store2.import_credentials({"bad": {"algo": "x",
                                           "ownership": {"company_id": "c"}}})


def test_authenticate_cross_space_neutral_401(tmp_path, monkeypatch):
    path = tmp_path / "auth_secrets.json"
    store = auth_mod.SecretStore(str(path))
    store.set_credential("a.user", CANARY, iterations=1000,
                         space_id="space-a")
    monkeypatch.setenv(auth_mod.AUTH_SECRETS_FILE_ENV, str(path))
    monkeypatch.setattr(auth_mod, "_reserve_login_attempt",
                        lambda keys: [1])
    # 他 Space 口令不可用：与错口令同一中性 401，不泄漏存在性
    with pytest.raises(auth_mod.AuthError) as exc:
        auth_mod.authenticate("a.user", CANARY, space_id="space-b")
    assert exc.value.status_code == 401
    assert exc.value.detail == "账号或密码不正确"
    assert CANARY not in str(exc.value.detail)
