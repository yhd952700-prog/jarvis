"""agent_id 员工存在校验（agent-existence）回归。

归属写入 agent_id 须员工真实存在且在归属 Space 内：不存在/跨
Space/未绑 Space 统一中性 404 agent_not_found、拒绝
（jarvis 本体=全部空间可配归属，见 test_jarvis_space_ownership）
零落库（含半落库）；legacy 无归属/无 agent_id/保留轮换不误伤；
Owner 全部空间读视图保留，成员只绑自己 Space 内员工。
"""
from __future__ import annotations

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import auth as auth_mod
from src.gateway import connect_apps as gcc
from src.gateway import model_hub_api, vault
from src.gateway.ai_management import GoalViewer
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault, OAuthStateError)
from src.model_hub.service import ModelHubService, NotFoundError
from src.model_hub.store import ModelHubStore
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore)

CANARY = "canary-agent-existence-4e7"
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
def _seed(tmp_path, monkeypatch):
    from src.company_space import (
        CompanySpaceStore, _reset_company_space_store)
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid, owner in (("co-a", "space-a", "alice"),
                            ("co-b", "space-b", "alice"),
                            ("co-c", "space-c", "bob")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, owner, 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    for bot, cid in (("bot-a", "co-a"), ("bot-b", "co-b"),
                     ("bot-c", "co-c")):
        st.bind_bot(bot, cid)
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore
    store = WorkbenchStore(wb)
    for bot, owner, cid, sid in (
            ("bot-a", "alice", "co-a", "space-a"),
            ("bot-b", "alice", "co-b", "space-b"),
            ("bot-c", "bob", "co-c", "space-c"),
            ("bot-free", "alice", "", "")):
        store.create_bot(owner, {"id": bot, "name": bot,
                                 "company_id": cid, "space_id": sid})
    yield tmp_path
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


def _move_bot(tmp_path, bot, sid, cid):
    conn = sqlite3.connect(str(tmp_path / "workbench.db"))
    conn.execute("UPDATE bots SET space_id=?, company_id=? WHERE id=?",
                 (sid, cid, bot))
    conn.commit(); conn.close()
    conn = sqlite3.connect(str(tmp_path / "company_space.db"))
    conn.execute(
        "UPDATE bot_bindings SET space_id=?, company_id=? WHERE bot_id=?",
        (sid, cid, bot))
    conn.commit(); conn.close()
    from src.company_space import _reset_company_space_store
    _reset_company_space_store()


# ---------------------------------------------------------------- central
def test_central_agent_existence_and_cross_space(_seed):
    from src.company_space import assert_ownership_space_exists
    ok = assert_ownership_space_exists(
        {"space_id": "space-a", "company_id": "co-a", "agent_id": "bot-a"})
    assert ok["space_id"] == "space-a"
    # 无 agent_id / legacy 放行
    assert assert_ownership_space_exists({"space_id": "space-a"})
    assert assert_ownership_space_exists(None) is None
    for meta in (
            {"space_id": "space-a", "agent_id": "bot-nope"},   # 不存在
            {"space_id": "space-a", "agent_id": "bot-b"},      # 跨 Space
            {"space_id": "space-a", "agent_id": "bot-free"},   # 未绑 Space
    ):
        with pytest.raises(LookupError) as ei:
            assert_ownership_space_exists(meta)
        assert str(ei.value) == "agent_not_found"
    # legacy 单边行：bots.space_id 空、binding 在位 -> 以 binding 为准
    conn = sqlite3.connect(str(_seed / "workbench.db"))
    conn.execute("UPDATE bots SET space_id='' WHERE id='bot-a'")
    conn.commit(); conn.close()
    assert assert_ownership_space_exists(
        {"space_id": "space-a", "agent_id": "bot-a"})
    # 双边不一致 fail-closed
    conn = sqlite3.connect(str(_seed / "workbench.db"))
    conn.execute("UPDATE bots SET space_id='space-b' WHERE id='bot-a'")
    conn.commit(); conn.close()
    with pytest.raises(LookupError):
        assert_ownership_space_exists(
            {"space_id": "space-a", "agent_id": "bot-a"})
    with pytest.raises(LookupError):
        assert_ownership_space_exists(
            {"space_id": "space-b", "agent_id": "bot-a"})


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


def test_vault_fake_or_cross_agent_rejected_zero_persist(vault_client):
    client, _store = vault_client
    for agent in ("bot-nope", "bot-b", "bot-free"):
        r = client.post("/v1/vault/entries", json=_login(
            "X", space_id="space-a", company_id="co-a", agent_id=agent))
        assert r.status_code == 404, (agent, r.text)
        assert r.json()["detail"]["code"] == "agent_not_found"
    assert client.get("/v1/vault/entries").json()["total"] == 0
    # 真员工同 Space 可绑；patch 到假员工拒绝且 label/归属未半改
    a = client.post("/v1/vault/entries", json=_login(
        "A", space_id="space-a", company_id="co-a", agent_id="bot-a"))
    assert a.status_code == 201, a.text
    assert a.json()["ownership"]["agent_id"] == "bot-a"
    aid = a.json()["id"]
    r = client.patch(f"/v1/vault/entries/{aid}", json={
        "label": "A2", "space_id": "space-a", "agent_id": "bot-nope"})
    assert r.status_code == 404
    got = client.get(f"/v1/vault/entries/{aid}",
                     params={"space_id": "space-a"})
    assert got.json()["label"] == "A"
    assert got.json()["ownership"]["agent_id"] == "bot-a"
    # import 假员工整批拒绝零落库
    r = client.post("/v1/vault/import", json={
        "entries": [_login("I1")], "space_id": "space-a",
        "agent_id": "bot-b"})
    assert r.status_code == 404
    assert client.get("/v1/vault/entries").json()["total"] == 1
    # legacy 条目与 label-only patch 不误伤；Owner 全部空间视图保留
    legacy = client.post("/v1/vault/entries", json=_login("L"))
    assert legacy.status_code == 201
    assert legacy.json()["ownership"] == LEGACY
    lid = legacy.json()["id"]
    r = client.patch(f"/v1/vault/entries/{lid}", json={"label": "L2"})
    assert r.status_code == 200, r.text
    assert client.get("/v1/vault/entries").json()["total"] == 2


def test_vault_legacy_fake_agent_row_not_injured(vault_client):
    client, store = vault_client
    # 存量行带旧假 agent_id（低层内部写模拟历史数据）：读/label
    # patch/解绑不复检，显式改绑新假值才拒绝。
    entry = {"id": "legacy1", "type": "login", "label": "old",
             "fields": {"username": "u", "password": CANARY},
             "created_at": "t", "updated_at": "t",
             "space_id": "space-a", "company_id": "co-a",
             "agent_id": "bot-ghost"}
    vault._store_set_entry(store, entry)
    got = client.get("/v1/vault/entries/legacy1",
                     params={"space_id": "space-a"})
    assert got.status_code == 200, got.text
    r = client.patch("/v1/vault/entries/legacy1", json={"label": "old2"})
    assert r.status_code == 200, r.text
    r = client.patch("/v1/vault/entries/legacy1", json={
        "space_id": "space-a", "agent_id": "bot-ghost2"})
    assert r.status_code == 404
    r = client.patch("/v1/vault/entries/legacy1",
                     json={"space_id": None})
    assert r.status_code == 200, r.text
    assert r.json()["ownership"] == LEGACY


# -------------------------------------------------------------- model hub
@pytest.fixture()
def mh(tmp_path):
    svc = ModelHubService(store=ModelHubStore(str(tmp_path / "mh.db")),
                          secret_store=InMemorySecretStore(),
                          agent_exists=lambda a: True)
    yield svc
    svc.close()


def test_model_hub_fake_or_cross_agent_rejected_zero_persist(mh):
    for agent in ("bot-nope", "bot-b"):
        with pytest.raises(NotFoundError) as ei:
            mh.create_provider(display_name="P", adapter_type="openai",
                               api_key=CANARY, space_id="space-a",
                               company_id="co-a", agent_id=agent)
        assert ei.value.code == "agent_not_found"
    assert mh.list_providers() == []
    prov = mh.create_provider(display_name="P", adapter_type="openai",
                              api_key=CANARY, space_id="space-a",
                              company_id="co-a", agent_id="bot-a")
    acct = prov["accounts"][0]["account_id"]
    assert prov["accounts"][0]["ownership"]["agent_id"] == "bot-a"
    with pytest.raises(NotFoundError):
        mh.set_account_ownership(acct, space_id="space-a",
                                 agent_id="bot-nope")
    with pytest.raises(NotFoundError):
        mh.set_credential(acct, CANARY + "2", space_id="space-a",
                          agent_id="bot-b")
    with pytest.raises(NotFoundError):
        mh.create_account(prov["provider_id"], "x", space_id="space-a",
                          agent_id="bot-nope")
    # 原归属/凭证不变，账号未多建
    assert mh.fetch_credential(acct, space_id="space-a") == CANARY
    assert len(mh.list_accounts(prov["provider_id"])) == 1
    # 轮换保留归属不复检；legacy provider 标注不冒充隔离
    mh.set_credential(acct, CANARY + "3")
    assert mh.fetch_credential(acct, space_id="space-a") == CANARY + "3"
    legacy = mh.create_provider(display_name="L", adapter_type="openai",
                                api_key=CANARY)
    assert legacy["accounts"][0]["ownership"] == LEGACY


def test_model_hub_patch_and_oauth_start_fake_agent(mh, _seed):
    prov = mh.create_provider(display_name="orig", adapter_type="openai",
                              api_key=CANARY, space_id="space-a",
                              agent_id="bot-a")
    model_hub_api._service = mh
    try:
        app = FastAPI()
        app.include_router(model_hub_api.router)
        _ctx_override(app)
        client = TestClient(app, raise_server_exceptions=False)
        r = client.patch(
            f"/api/v2/model-hub/providers/{prov['provider_id']}",
            json={"display_name": "changed", "space_id": "space-a",
                  "agent_id": "bot-nope"})
        assert r.status_code == 404, r.text
        assert r.json()["detail"]["error"]["code"] == "agent_not_found"
        assert mh.get_provider(prov["provider_id"])["display_name"] == "orig"
        # oauth start 假员工 404、不建 pending
        before = len(model_hub_api._pending_oauth)
        r = client.post("/api/v2/model-hub/oauth/start", json={
            "custom": {"name": "F", "authorization_url": "https://x/a",
                       "token_url": "https://x/t", "client_id": "c",
                       "scopes": ["openid"],
                       "redirect_uri": "https://127.0.0.1/cb"},
            "client_id": "c", "redirect_uri": "https://127.0.0.1/cb",
            "space_id": "space-a", "agent_id": "bot-b"})
        assert r.status_code == 404, r.text
        assert len(model_hub_api._pending_oauth) == before
        # oauth pending 员工发起后迁出 Space：callback 兑换前拒绝
        r = client.post("/api/v2/model-hub/oauth/start", json={
            "custom": {"name": "F", "authorization_url": "https://x/a",
                       "token_url": "https://x/t", "client_id": "c",
                       "scopes": ["openid"],
                       "redirect_uri": "https://127.0.0.1/cb"},
            "client_id": "c", "redirect_uri": "https://127.0.0.1/cb",
            "space_id": "space-a", "agent_id": "bot-a"})
        assert r.status_code == 200, r.text
        state = r.json()["state"]
        _move_bot(_seed, "bot-a", "space-b", "co-b")
        r = client.post("/api/v2/model-hub/oauth/callback", json={
            "state": state, "code": "code-x"})
        assert r.status_code == 404, r.text
        assert r.json()["detail"]["error"]["code"] == "agent_not_found"
        assert len(mh.list_providers()) == 1
    finally:
        model_hub_api._service = None


# --------------------------------------------------------- connection ctr
@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"),
                            vault=InMemoryCredentialVault())


def test_connection_fake_or_cross_agent_rejected_zero_persist(center):
    for agent in ("bot-nope", "bot-b"):
        with pytest.raises(LookupError) as ei:
            center.connect_notion(token=CANARY, validator=lambda t: True,
                                  space_id="space-a", company_id="co-a",
                                  agent_id=agent)
        assert str(ei.value) == "agent_not_found"
    assert center.get("notion") is None
    assert center.vault.get("connctr/notion") is None
    with pytest.raises(LookupError):
        center.set_ownership("github", space_id="space-a",
                             agent_id="bot-nope")
    assert center.get("github") is None  # ensure_entry 未凭空建行
    with pytest.raises(LookupError):
        center.upsert_connected(
            "slack", scopes=[], credential_ref="connctr/slack",
            ownership={"space_id": "space-a", "agent_id": "bot-b"})
    assert center.get("slack") is None
    # 真员工可绑；改绑假员工拒绝原归属不变
    center.connect_notion(token=CANARY, validator=lambda t: True,
                          space_id="space-a", company_id="co-a",
                          agent_id="bot-a")
    assert center.get("notion")["ownership"]["agent_id"] == "bot-a"
    with pytest.raises(LookupError):
        center.set_ownership("notion", space_id="space-a",
                             agent_id="bot-nope")
    assert center.get("notion")["ownership"]["agent_id"] == "bot-a"
    # begin_oauth 假员工不建 pending
    with pytest.raises(LookupError):
        center.begin_oauth("github", redirect_uri="http://127.0.0.1/cb",
                           client_id="c", space_id="space-a",
                           agent_id="bot-nope")
    assert center._states == {}


def test_connection_oauth_callback_agent_moved_rejected(center, _seed):
    begun = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb", client_id="c",
        space_id="space-a", company_id="co-a", agent_id="bot-a")
    _move_bot(_seed, "bot-a", "space-b", "co-b")
    exchanged = []
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code="x", state=begun["state"],
            token_exchange=lambda payload: exchanged.append(1) or
            {"access_token": CANARY})
    assert exchanged == []  # 换 token 前拒绝
    assert center.get("github") is None
    assert center.vault.get("connctr/github") is None


def test_connection_member_only_own_space_agent(center):
    # 账号面无 agent 归属字段：员工可用性走 tool grant + authorize
    # 空间门——他 Space 员工授权判定拒绝，自己 Space 员工放行。
    from src.integrations.connect_apps import ConnectAppsService
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    gcc.set_center(center)
    gcc.set_service(svc)
    try:
        app = FastAPI()
        app.include_router(gcc.router)
        _ctx_override(app, principal="bob", is_root=False)
        client = TestClient(app, raise_server_exceptions=False)
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "s",
            "space_id": "space-c", "company_id": "co-c"})
        assert r.status_code == 200, r.text
        aid = r.json()["account_id"]
        r = client.post(f"/v1/connect-apps/accounts/{aid}/connect-slack",
                        json={"bot_token": "xoxb-x",
                              "signing_secret": CANARY})
        assert r.status_code == 200, r.text
        # alice Space 的员工 bot-a：未授权判定拒绝（fail-closed）
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "bot-a", "tool_id": "*",
                              "operation": "read",
                              "space_id": "space-c"})
        assert r.status_code == 200, r.text
        assert r.json()["allowed"] is False
        # 自己 Space 内员工 bot-c 授权后放行
        r = client.put(f"/v1/connect-apps/accounts/{aid}/visible-bots",
                       json={"visible_bots": ["bot-c"]})
        assert r.status_code == 200, r.text
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "bot-c", "tool_id": "*",
                              "operation": "read",
                              "space_id": "space-c"})
        assert r.json()["allowed"] is True, r.text
    finally:
        gcc.set_center(None)
        gcc.set_service(None)


# ------------------------------------------------------------------- auth
def test_auth_fake_or_cross_agent_rejected_zero_persist(tmp_path):
    store = auth_mod.CredentialFileStore(str(tmp_path / "auth.json"))
    assert store.set_credential("a.user", CANARY, iterations=1000,
                                space_id="space-a", company_id="co-a",
                                agent_id="bot-a")
    for agent in ("bot-nope", "bot-b"):
        with pytest.raises(LookupError) as ei:
            store.set_ownership("a.user", {"space_id": "space-a",
                                           "agent_id": agent})
        assert str(ei.value) == "agent_not_found"
        with pytest.raises(LookupError):
            store.set_credential("a.user", CANARY + "2", iterations=1000,
                                 space_id="space-a", agent_id=agent)
    # 旧口令/归属仍有效（拒绝未落库）
    assert auth_mod.verify_credential(
        CANARY, store.credential_for("a.user", space_id="space-a"))
    # 恢复路径保留：备份归属原样恢复（含旧假 agent_id），不锁死迁移
    assert store.import_credentials({"b.user": {
        "algo": "x", "ownership": {"space_id": "space-a",
                                   "agent_id": "bot-ghost"}}}) == 1
    assert store.credential_for("b.user") is not None
    # 轮换保留归属不复检；解绑回 legacy
    assert store.set_credential("a.user", CANARY + "3", iterations=1000)
    assert store.set_ownership("a.user", None)
    assert auth_mod.describe_credential(
        store.credential_for("a.user"))["ownership"] == LEGACY
