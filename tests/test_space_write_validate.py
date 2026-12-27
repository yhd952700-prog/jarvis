"""Space 写入校验收敛（space-write-validate）回归。

归属写入 Space 必须真实存在：不存在 404/配对不一致 403/形态错
保留各面既有码，拒绝零落库（含半落库）；全部空间不限域只剩
Owner 管理面，成员省略只看 global_legacy、自报他 Space 404；
旧无归属 global_legacy 标注未隔离，不冒充隔离。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import auth as auth_mod
from src.gateway import connect_apps as gcc
from src.gateway import model_hub_api, vault
from src.gateway.ai_management import GoalViewer
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault)
from src.model_hub.service import (
    ModelHubService, NotFoundError, SpaceIsolationError)
from src.model_hub.store import ModelHubStore
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore)

CANARY = "canary-space-write-3d8"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}



@pytest.fixture(autouse=True)
def _fake_upstream_validators(monkeypatch):
    """假上游验证通过：本文件不测上游校验口径（回归测试锁定），
    避免假 token 碰真网。"""
    import src.integrations.connection_center as _cc
    monkeypatch.setattr(_cc, "_default_slack_validator",
                        lambda token: True)
    monkeypatch.setattr(_cc, "_default_wordpress_validator",
                        lambda u, n, p: True)

@pytest.fixture(autouse=True)
def _seed_real_spaces(tmp_path, monkeypatch):
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    # alice 的双 Space + bob 的 Space（成员跨域用）
    for cid, sid, owner in (("co-a", "space-a", "alice"),
                            ("co-b", "space-b", "alice"),
                            ("co-c", "space-c", "bob")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, owner, 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    yield
    _reset_company_space_store()


def _ctx_override(app, principal="alice", is_root=True):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    node = _standalone_node(principal)
    if not is_root:
        from dataclasses import replace
        node = replace(node, parent_id="alice", depth=1)
    ctx = lambda: AccountContext(  # noqa: E731
        principal=principal, node=node, subtree=(principal,),
        standalone=is_root)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


# ------------------------------------------------------------------ vault
@pytest.fixture()
def vault_client(tmp_path, monkeypatch):
    instance = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: instance)
    app = FastAPI()
    viewer = GoalViewer(principal="alice", subtree=("alice",), is_root=True)
    app.include_router(vault.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False), instance


def _login(label, **kw):
    body = {"type": "login", "label": label,
            "fields": {"username": "u", "password": CANARY}}
    body.update(kw)
    return body


def test_vault_fake_space_rejected_zero_persist(vault_client):
    client, store = vault_client
    r = client.post("/v1/vault/entries",
                    json=_login("X", space_id="space-nope"))
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "company_or_space_not_found"
    # 配对不一致 403；形态错 422 保留
    r = client.post("/v1/vault/entries",
                    json=_login("X", space_id="space-a", company_id="co-b"))
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "space_isolation"
    r = client.post("/v1/vault/entries",
                    json=_login("X", space_id="has space"))
    assert r.status_code == 422
    assert client.get("/v1/vault/entries").json()["total"] == 0
    # 真 Space 可绑；patch 到假 Space 拒绝且原归属不变
    a = client.post("/v1/vault/entries",
                    json=_login("A", space_id="space-a", company_id="co-a"))
    assert a.status_code == 201, a.text
    aid = a.json()["id"]
    r = client.patch(f"/v1/vault/entries/{aid}",
                     json={"label": "A2", "space_id": "space-nope"})
    assert r.status_code == 404
    got = client.get(f"/v1/vault/entries/{aid}",
                     params={"space_id": "space-a"})
    assert got.json()["label"] == "A"
    assert got.json()["ownership"]["space_id"] == "space-a"
    # import 假 Space 整批拒绝零落库
    r = client.post("/v1/vault/import", json={
        "entries": [_login("I1"), _login("I2")], "space_id": "space-nope"})
    assert r.status_code == 404
    assert client.get("/v1/vault/entries").json()["total"] == 1
    # 假 Space 查询不得借 legacy 可见：先建 legacy 条目
    legacy = client.post("/v1/vault/entries", json=_login("L"))
    assert legacy.status_code == 201
    assert legacy.json()["ownership"] == LEGACY
    lid = legacy.json()["id"]
    assert client.get("/v1/vault/entries",
                      params={"space_id": "space-nope"}).status_code == 404
    assert client.get(f"/v1/vault/entries/{lid}",
                      params={"space_id": "space-nope"}).status_code == 404
    # Owner 全部空间视图保留（省略不限域、逐条标注）
    listed = client.get("/v1/vault/entries").json()
    assert listed["total"] == 2
    assert CANARY not in str(listed)


# -------------------------------------------------------------- model hub
@pytest.fixture()
def mh(tmp_path):
    svc = ModelHubService(store=ModelHubStore(str(tmp_path / "mh.db")),
                          secret_store=InMemorySecretStore(),
                          agent_exists=lambda a: True)
    yield svc
    svc.close()


def test_model_hub_fake_space_rejected_zero_persist(mh):
    with pytest.raises(NotFoundError) as ei:
        mh.create_provider(display_name="P", adapter_type="openai",
                           api_key=CANARY, space_id="space-nope")
    assert ei.value.code == "company_or_space_not_found"
    with pytest.raises(SpaceIsolationError):
        mh.create_provider(display_name="P", adapter_type="openai",
                           space_id="space-a", company_id="co-b")
    assert mh.list_providers() == []
    prov = mh.create_provider(display_name="P", adapter_type="openai",
                              api_key=CANARY, space_id="space-a",
                              company_id="co-a")
    acct = prov["accounts"][0]["account_id"]
    with pytest.raises(NotFoundError):
        mh.set_account_ownership(acct, space_id="space-nope")
    with pytest.raises(NotFoundError):
        mh.set_credential(acct, CANARY + "2", space_id="space-nope")
    # 原归属/凭证不变
    assert mh.fetch_credential(acct, space_id="space-a") == CANARY
    # legacy provider 标注不冒充隔离
    legacy = mh.create_provider(display_name="L", adapter_type="openai",
                                api_key=CANARY)
    assert legacy["accounts"][0]["ownership"] == LEGACY


def test_model_hub_patch_fake_space_no_partial_write(mh, tmp_path):
    prov = mh.create_provider(display_name="orig", adapter_type="openai",
                              api_key=CANARY, space_id="space-a")
    model_hub_api._service = mh
    try:
        app = FastAPI()
        app.include_router(model_hub_api.router)
        _ctx_override(app)
        client = TestClient(app, raise_server_exceptions=False)
        r = client.patch(
            f"/api/v2/model-hub/providers/{prov['provider_id']}",
            json={"display_name": "changed", "space_id": "space-nope"})
        assert r.status_code == 404, r.text
        # 半落库防线：display_name 未被先改
        assert mh.get_provider(prov["provider_id"])["display_name"] == "orig"
        # oauth start 假 Space 404、不建 pending
        r = client.post("/api/v2/model-hub/oauth/start", json={
            "custom": {"name": "F", "authorization_url": "https://x/a",
                       "token_url": "https://x/t", "client_id": "c"},
            "client_id": "c", "redirect_uri": "http://127.0.0.1/cb",
            "space_id": "space-nope"})
        assert r.status_code == 404, r.text
        # 假 Space 列表查询 404（不借 legacy 可见）
        assert client.get("/api/v2/model-hub/providers",
                          params={"space_id": "space-nope"}
                          ).status_code == 404
    finally:
        model_hub_api._service = None


# --------------------------------------------------------- connection ctr
@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"),
                            vault=InMemoryCredentialVault())


def test_connection_fake_space_rejected_zero_persist(center):
    with pytest.raises(LookupError):
        center.connect_notion(token=CANARY, validator=lambda t: True,
                              space_id="space-nope")
    assert center.get("notion") is None
    assert center.vault.get("connctr/notion") is None
    with pytest.raises(LookupError):
        center.set_ownership("github", space_id="space-nope")
    assert center.get("github") is None  # ensure_entry 未凭空建行
    with pytest.raises(Exception) as ei:
        center.set_ownership("github", space_id="space-a",
                             company_id="co-b")
    assert ei.value.__class__.__name__ == "IsolationError"
    assert center.get("github") is None


def test_connection_member_unlimited_converged(center):
    # alice(root) 建 space-a 账号 + 全局账号
    from src.integrations.connect_apps import ConnectAppsService
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    notion = svc.create_account(
        "notion", label="n", owner_principal="alice",
        space_id="space-a", company_id="co-a")
    svc.connect_api_key(notion["account_id"], api_key=CANARY,
                        actor="alice")
    wordpress = svc.create_account(
        "wordpress", label="w", owner_principal="alice")
    svc.connect_wordpress(
        wordpress["account_id"], site_url="https://x", username="u",
        app_password=CANARY, actor="alice",
        validator=lambda *a: True)
    gcc.set_center(center)
    gcc.set_service(svc)
    try:
        # 成员 bob：只看自己账号，他人账号不可见
        app = FastAPI()
        app.include_router(gcc.router)
        _ctx_override(app, principal="bob", is_root=False)
        client = TestClient(app, raise_server_exceptions=False)
        listed = client.get("/v1/connect-apps/accounts").json()
        assert listed["accounts"] == []
        assert client.get(
            f"/v1/connect-apps/accounts/{notion['account_id']}"
        ).status_code == 404
        # 成员造全局账号 / 动他人账号全拒绝零副作用
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "s"})
        assert r.status_code == 403
        assert client.post(
            f"/v1/connect-apps/accounts/{wordpress['account_id']}/revoke",
            json={}).status_code == 404
        r = client.put(
            f"/v1/connect-apps/accounts/{notion['account_id']}/ownership",
            json={"space_id": "space-a", "company_id": "co-a"})
        assert r.status_code == 404
        assert svc.get_account(
            notion["account_id"], is_root=True)["space_id"] == "space-a"
        assert svc.get_account(
            wordpress["account_id"], is_root=True)["status"] == "connected"
        # 成员绑自己 Space 可行（space-c 属 bob）
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "s",
            "space_id": "space-c", "company_id": "co-c"})
        assert r.status_code == 200, r.text
        slack_id = r.json()["account_id"]
        assert r.json()["space_id"] == "space-c"
        r = client.post(
            f"/v1/connect-apps/accounts/{slack_id}/connect-slack",
            json={"bot_token": "xoxb-x", "signing_secret": CANARY})
        assert r.status_code == 200, r.text
        # 假 Space 改绑拒绝，原归属不动
        r = client.put(
            f"/v1/connect-apps/accounts/{slack_id}/ownership",
            json={"space_id": "space-nope"})
        assert r.status_code in (403, 404), r.text
        assert svc.get_account(
            slack_id, is_root=True)["space_id"] == "space-c"
        # 成员撤销自己账号可行
        r = client.post(
            f"/v1/connect-apps/accounts/{slack_id}/revoke", json={})
        assert r.status_code == 200, r.text
        assert svc.get_account(
            slack_id, is_root=True)["status"] == "revoked"
    finally:
        gcc.set_center(None)
        gcc.set_service(None)


# ------------------------------------------------------------------- auth
def test_auth_fake_space_rejected_zero_persist(tmp_path):
    store = auth_mod.CredentialFileStore(str(tmp_path / "auth.json"))
    assert store.set_credential("a.user", CANARY, iterations=1000,
                                space_id="space-a", company_id="co-a")
    with pytest.raises(LookupError):
        store.set_ownership("a.user", {"space_id": "space-nope"})
    assert store.credential_for("a.user", space_id="space-a") is not None
    with pytest.raises(LookupError):
        store.set_credential("a.user", CANARY + "2", iterations=1000,
                             space_id="space-nope")
    # 旧口令仍有效（拒绝未落库）
    assert auth_mod.verify_credential(
        CANARY, store.credential_for("a.user"))
    # 恢复路径保留：备份不含 company_space，归属原样恢复不拒绝
    # （形态损坏仍拒绝，见 secret-space-rest）；省略 Space 登录可用
    assert store.import_credentials({"b.user": {
        "algo": "x", "ownership": {"space_id": "space-nope"}}}) == 1
    assert store.credential_for("b.user") is not None
    assert store.credential_for("b.user", space_id="space-a") is None
    # 轮换保留归属不复检；解绑回 legacy 标注
    assert store.set_credential("a.user", CANARY + "3", iterations=1000)
    assert store.credential_for("a.user", space_id="space-b") is None
    assert store.set_ownership("a.user", None)
    assert auth_mod.describe_credential(
        store.credential_for("a.user"))["ownership"] == LEGACY
