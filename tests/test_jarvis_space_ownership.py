"""jarvis 本体 space 归属（n 第3线）回归。

本体归属=全部空间：归属写入可配任意真实存在且调用方有权
的 Space，不误报不存在/跨 Space；但本体能配归属 != 能绕
隔离——条目仍只属写入的 Space（跨 Space scope 不可见）、
成员借本体写他人 Space 仍中性 404、普通员工跨 Space 中性
404 不变、本体不钉单一 Space（bind_bot 拒绝、
resolve_bot_space 仍 None）。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import connect_apps as gcc
from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault)
from src.model_hub.service import ModelHubService
from src.model_hub.store import ModelHubStore
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore)

CANARY = "canary-jarvis-space-7d2"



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
            ("bot-c", "bob", "co-c", "space-c")):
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


# ---------------------------------------------------------------- central
def test_central_jarvis_all_spaces_but_no_backdoor():
    from src.company_space import (
        IsolationError, assert_ownership_space_exists,
        resolve_bot_space)
    # 本体可配任意真实 Space（双 Space 均可），无需 bots 行
    for sid, cid in (("space-a", "co-a"), ("space-b", "co-b")):
        ok = assert_ownership_space_exists(
            {"space_id": sid, "company_id": cid, "agent_id": "jarvis"},
            owners=["alice"])
        assert ok["space_id"] == sid
    # owners 不符：成员借本体写他人 Space 仍中性拒绝
    with pytest.raises(LookupError) as ei:
        assert_ownership_space_exists(
            {"space_id": "space-a", "agent_id": "jarvis"},
            owners=["bob"])
    assert str(ei.value) == "company_or_space_not_found"
    # 假 Space / company 配对错：本体不豁免
    with pytest.raises(LookupError):
        assert_ownership_space_exists(
            {"space_id": "space-nope", "agent_id": "jarvis"})
    with pytest.raises(IsolationError):
        assert_ownership_space_exists(
            {"space_id": "space-a", "company_id": "co-b",
             "agent_id": "jarvis"})
    # 大小写异体非本体；普通员工跨 Space 中性 404 不变
    for agent in ("Jarvis", "JARVIS", "bot-b", "bot-nope"):
        with pytest.raises(LookupError) as ei:
            assert_ownership_space_exists(
                {"space_id": "space-a", "agent_id": agent})
        assert str(ei.value) == "agent_not_found", agent
    # 本体不钉单一 Space
    assert resolve_bot_space("jarvis") is None


def test_store_jarvis_not_pinned_but_records_attributable(_seed):
    from src.company_space import CompanySpaceStore, IsolationError
    st = CompanySpaceStore(str(_seed / "company_space.db"))
    try:
        with pytest.raises(IsolationError):
            st.bind_bot("jarvis", "co-a")
        assert st.bot_binding("jarvis") is None
        assert all(b["bot_id"] != "jarvis"
                   for b in st.bots_in_space("space-a"))
        # records 可归属本体（任一真实 Space）；假 Space 拒绝
        rid = st.add_record("space-a", "note", "x", "jarvis")
        assert st.records("space-a")[0]["record_id"] == rid
        assert st.records("space-a")[0]["bot_id"] == "jarvis"
        assert st.records("space-b") == []
        with pytest.raises(LookupError):
            st.add_record("space-nope", "note", "x", "jarvis")
        # 普通员工跨 Space records 仍拒绝
        with pytest.raises(IsolationError):
            st.add_record("space-b", "note", "x", "bot-a")
    finally:
        st.close()


def test_space_guard_jarvis_real_space_only_member_still_blocked():
    from fastapi import HTTPException
    from src.gateway.account_context import (
        AccountContext, _standalone_node)
    from src.gateway.space_guard import (
        assert_agent_in_space, require_agent_read)
    assert_agent_in_space("jarvis", "space-a")
    assert_agent_in_space("jarvis", "space-b")
    with pytest.raises(HTTPException) as ei:
        assert_agent_in_space("jarvis", "space-nope")
    assert ei.value.status_code == 404
    with pytest.raises(HTTPException):
        assert_agent_in_space("bot-a", "space-b")
    # 成员读本体：可见性先拦（本体非成员员工），不因全部空间放行
    from dataclasses import replace
    node = replace(_standalone_node("bob"), parent_id="alice", depth=1)
    member = AccountContext(principal="bob", node=node,
                            subtree=("bob",), standalone=False)
    with pytest.raises(HTTPException) as ei:
        require_agent_read(member, "jarvis", "space-c")
    assert ei.value.status_code == 404
    root = AccountContext(principal="alice",
                          node=_standalone_node("alice"),
                          subtree=("alice",), standalone=True)
    require_agent_read(root, "jarvis", "space-a")


# ------------------------------------------------------------------ vault
@pytest.fixture()
def vault_client(tmp_path, monkeypatch):
    instance = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: instance)
    app = FastAPI()
    viewer = GoalViewer(principal="alice", subtree=("alice",),
                        is_root=True)
    app.include_router(
        vault.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


def test_vault_jarvis_entry_scoped_to_written_space(vault_client):
    client = vault_client
    body = {"type": "login", "label": "J",
            "fields": {"username": "u", "password": CANARY},
            "space_id": "space-a", "company_id": "co-a",
            "agent_id": "jarvis"}
    r = client.post("/v1/vault/entries", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["ownership"]["agent_id"] == "jarvis"
    assert r.json()["ownership"]["space_id"] == "space-a"
    jid = r.json()["id"]
    # 同 Space 可读；跨 Space scope 不可见（本体不绕隔离）
    got = client.get(f"/v1/vault/entries/{jid}",
                     params={"space_id": "space-a"})
    assert got.status_code == 200, got.text
    got_b = client.get(f"/v1/vault/entries/{jid}",
                       params={"space_id": "space-b"})
    assert got_b.status_code == 404, got_b.text
    lst_b = client.get("/v1/vault/entries",
                       params={"space_id": "space-b"})
    assert all(e["id"] != jid for e in lst_b.json()["entries"])
    # 改绑到另一 Space 的本体归属可写，之后只在新 Space 可见
    r = client.patch(f"/v1/vault/entries/{jid}", json={
        "space_id": "space-b", "company_id": "co-b",
        "agent_id": "jarvis"})
    assert r.status_code == 200, r.text
    assert client.get(f"/v1/vault/entries/{jid}",
                      params={"space_id": "space-a"}).status_code == 404
    assert client.get(f"/v1/vault/entries/{jid}",
                      params={"space_id": "space-b"}).status_code == 200


# -------------------------------------------------------------- model hub
def test_model_hub_jarvis_ownership_scoped(tmp_path):
    svc = ModelHubService(store=ModelHubStore(str(tmp_path / "mh.db")),
                          secret_store=InMemorySecretStore(),
                          agent_exists=lambda a: True)
    try:
        prov = svc.create_provider(
            display_name="P", adapter_type="openai", api_key=CANARY,
            space_id="space-a", company_id="co-a", agent_id="jarvis")
        acct = prov["accounts"][0]["account_id"]
        assert prov["accounts"][0]["ownership"]["agent_id"] == "jarvis"
        assert svc.fetch_credential(acct, space_id="space-a") == CANARY
        with pytest.raises(Exception):
            svc.fetch_credential(acct, space_id="space-b")
    finally:
        svc.close()


# --------------------------------------------------------- connection ctr
def test_connection_member_jarvis_own_space_only(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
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
        # 成员写他人 Space：中性 404 零落库
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "s",
            "space_id": "space-a", "company_id": "co-a"})
        assert r.status_code == 404, r.text
        assert svc.list_accounts(is_root=True) == []
        # 自己 Space 内建号 + 本体员工授权判定放行（全部空间语义）
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "s",
            "space_id": "space-c", "company_id": "co-c"})
        assert r.status_code == 200, r.text
        aid = r.json()["account_id"]
        assert r.json()["space_id"] == "space-c"
        r = client.post(f"/v1/connect-apps/accounts/{aid}/connect-slack",
                        json={"bot_token": "xoxb-x",
                              "signing_secret": CANARY})
        assert r.status_code == 200, r.text
        r = client.put(f"/v1/connect-apps/accounts/{aid}/visible-bots",
                       json={"visible_bots": ["jarvis"]})
        assert r.status_code == 200, r.text
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "jarvis", "tool_id": "*",
                              "operation": "read",
                              "space_id": "space-c"})
        assert r.json()["allowed"] is True, r.text
    finally:
        gcc.set_center(None)
        gcc.set_service(None)
