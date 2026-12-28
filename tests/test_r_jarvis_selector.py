"""JARVIS 本体进 agent 选择器（batch r 线3）契约/行为回归。

根因（实盘探针）：GET /v1/workbench/bots 只返回预建贾维斯 Bot 行
（jarvis-bot-*、space_id=""、prebuilt=true），无本体行；前端
agentOptionsForSpace 按 space_id 一致 + 非 prebuilt 过滤，本体双重
被排除。后端守卫 assert_ownership_space_exists 只认本体真值 id
"jarvis"（batch n 全部空间语义）配任意真实 Space，预建行 id 绑
归属必 agent_not_found。故缺口在数据源层：后端加法暴露
jarvis_agent 真值，前端按全部空间语义入选；payload 键集不变
（drift subset 不变），条目仍只属写入的 Space，不开后门。
桌面+手机同源同一 AgentPicker/useAgents。
"""
from __future__ import annotations

import pathlib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
CANARY = "canary-r3-secret-9c2"
LEGACY = {"scope": "global_legacy", "space_id": None, "company_id": None,
          "agent_id": None, "isolated": False}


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
    st.bind_bot("bot-a", "co-a")
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore, _reset_workbench_store
    # Endpoint reads the singleton; a prior test's singleton
    # points at its own tmp DB and alice's bots read empty.
    _reset_workbench_store()
    store = WorkbenchStore(wb)
    store.create_bot("alice", {"id": "bot-a", "name": "bot-a",
                               "company_id": "co-a", "space_id": "space-a"})
    yield tmp_path
    _reset_workbench_store()
    _reset_company_space_store()


def _override(app, principal="alice"):
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    ctx = lambda: AccountContext(  # noqa: E731
        principal=principal, node=_standalone_node(principal),
        subtree=(principal,), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx


def test_bots_payload_exposes_jarvis_agent_true_id_not_a_bot_row():
    from src.company_space import JARVIS_AGENT_ID
    from src.gateway import workbench as wb
    from src.workbench.store import JARVIS_ID
    # 两处真值常量必须同值，守卫认的 id 即选择器拿到的 id。
    assert JARVIS_ID == JARVIS_AGENT_ID == "jarvis"
    app = FastAPI()
    app.include_router(wb.router)
    _override(app)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/v1/workbench/bots?include_archived=true")
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["jarvis_agent"] == {
        "id": "jarvis", "name": "JARVIS", "all_spaces": True}
    # 本体不进 bots 数组、不污染计数；Hughes 定版无系统预建 Bot，
    # 数组里只有自建 bot-a，绝无 jarvis-bot-* 预建行。
    ids = [b["id"] for b in data["bots"]]
    assert "jarvis" not in ids
    assert ids == ["bot-a"]
    assert data["count"] == len(data["bots"]) == len(ids) == 1
    prebuilt = [b for b in data["bots"] if b.get("prebuilt")]
    assert prebuilt == []
    assert not any(b["id"].startswith("jarvis-bot-") for b in data["bots"])


def test_vault_bind_jarvis_any_space_no_backdoor(tmp_path):
    from src.gateway import vault
    from src.gateway.ai_management import GoalViewer
    from src.security.secret_store import LocalEncryptedSecretStore
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    import unittest.mock as mock
    with mock.patch.object(vault, "_get_store", lambda: store):
        app = FastAPI()
        viewer = GoalViewer(principal="alice", subtree=("alice",),
                            is_root=True)
        app.include_router(
            vault.build_router(viewer_dependency=lambda: viewer))
        client = TestClient(app, raise_server_exceptions=False)

        def login(label, **kw):
            body = {"type": "login", "label": label,
                    "fields": {"username": "u", "password": CANARY}}
            body.update(kw)
            return body

        # 本体可绑任意真实 Space（双 Space 均可），条目只属写入 Space。
        for sid, cid in (("space-a", "co-a"), ("space-b", "co-b")):
            bound = client.post("/v1/vault/entries", json=login(
                "J-" + sid, space_id=sid, company_id=cid,
                agent_id="jarvis"))
            assert bound.status_code == 201, bound.text
            assert bound.json()["ownership"]["agent_id"] == "jarvis"
            assert bound.json()["ownership"]["space_id"] == sid
            assert CANARY not in bound.text
        # 不开后门：假 Space 本体不豁免；预建行 id 不是本体，仍 404；
        # 大小写异体非本体。
        fake_space = client.post("/v1/vault/entries", json=login(
            "Fake", space_id="space-nope", company_id="co-a",
            agent_id="jarvis"))
        assert fake_space.status_code == 404, fake_space.text
        prebuilt = client.post("/v1/vault/entries", json=login(
            "Pre", space_id="space-a", company_id="co-a",
            agent_id="jarvis-bot-522b276a356b"))
        assert prebuilt.status_code == 404, prebuilt.text
        assert prebuilt.json()["detail"]["code"] == "agent_not_found"
        case = client.post("/v1/vault/entries", json=login(
            "Case", space_id="space-a", company_id="co-a",
            agent_id="Jarvis"))
        assert case.status_code == 404, case.text
        # 全局态绑本体仍是假绑定（无 space 的 agent 拒绝）。
        global_fake = client.post("/v1/vault/entries", json=login(
            "GF", space_id="", company_id="", agent_id="jarvis"))
        assert global_fake.status_code == 422, global_fake.text


def test_connection_ownership_bind_jarvis(tmp_path):
    # 账号面等价（旧单条目面已删）：改绑 Space + 本体员工授权。
    from src.gateway import connect_apps as gcc
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    account = svc.create_account(
        "notion", label="n", owner_principal="alice",
        space_id="space-a", company_id="co-a")
    svc.connect_api_key(account["account_id"],
                        api_key="ntn_" + CANARY, actor="alice")
    aid = account["account_id"]
    gcc.set_center(center)
    gcc.set_service(svc)
    try:
        app = FastAPI()
        app.include_router(gcc.router)
        _override(app)
        client = TestClient(app, raise_server_exceptions=False)
        # 改绑到另一真实 Space + 本体员工授权判定放行。
        rebound = client.put(
            f"/v1/connect-apps/accounts/{aid}/ownership",
            json={"space_id": "space-b", "company_id": "co-b"})
        assert rebound.status_code == 200, rebound.text
        assert rebound.json()["space_id"] == "space-b"
        assert CANARY not in rebound.text
        r = client.put(f"/v1/connect-apps/accounts/{aid}/visible-bots",
                       json={"visible_bots": ["jarvis"]})
        assert r.status_code == 200, r.text
        r = client.post(f"/v1/connect-apps/accounts/{aid}/authorize",
                        json={"agent_id": "jarvis", "tool_id": "*",
                              "operation": "read",
                              "space_id": "space-b"})
        assert r.json()["allowed"] is True, r.text
        # 配错 company 配对仍拒绝，原归属不动。
        mismatch = client.put(
            f"/v1/connect-apps/accounts/{aid}/ownership",
            json={"space_id": "space-b", "company_id": "co-a"})
        assert mismatch.status_code in (400, 403, 404), mismatch.text
        assert svc.get_account(aid, is_root=True)["space_id"] == "space-b"
    finally:
        gcc.set_center(None)
        gcc.set_service(None)
