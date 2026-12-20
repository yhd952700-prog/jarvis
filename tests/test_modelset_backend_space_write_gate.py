"""连接模型双中心收敛分片 A：Hub 写面 Space 门控 + 订阅诚实态。

跨 Space 读/改/删/引用模型配置一律中性 404 且零副作用
（字段/状态/凭证/审计/全局默认/绑定全不变）；省略 space_id 为
Owner 不限域（既有行为不回归）；同 Space 写与默认/备用解析正常。
订阅预设永不冒充已配置/已连接：无 client_id 明确 not_configured。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import model_hub_api
from src.model_hub import ModelHubService, ModelHubStore, NotFoundError
from src.model_hub.oauth import list_subscription_presets
from src.security.secret_store import InMemorySecretStore

CANARY = "canary-modelset-key-7d2"


@pytest.fixture(autouse=True)
def _seed_spaces(tmp_path, monkeypatch):
    from src.company_space import CompanySpaceStore, _reset_company_space_store
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    st = CompanySpaceStore(db)
    for cid, sid in (("co-a", "space-a"), ("co-b", "space-b")):
        st._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                         (cid, cid, "alice", 0))
        st._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                         (sid, cid, cid, 0))
    st._conn.commit()
    st.close()
    _reset_company_space_store()
    yield
    _reset_company_space_store()


@pytest.fixture()
def svc(tmp_path):
    service = ModelHubService(
        store=ModelHubStore(str(tmp_path / "mh.db")),
        secret_store=InMemorySecretStore(),
        agent_exists=lambda agent_id: agent_id in ("agent-1",),
    )
    yield service
    service.close()


@pytest.fixture()
def owned(svc):
    """space-a 拥有的 provider+model（凭证只存 credential_ref）。"""
    provider = svc.create_provider(
        display_name="A 的供应商", adapter_type="openai",
        base_url="https://api.example.com/v1", api_key=CANARY,
        space_id="space-a", company_id="co-a")
    model = svc.create_model(provider["provider_id"], "gpt-a",
                             space_id="space-a")
    fallback = svc.create_model(provider["provider_id"], "gpt-a-mini",
                                space_id="space-a")
    return provider, model, fallback


def test_cross_space_read_modify_delete_neutral_404_zero_side_effect(svc, owned):
    provider, model, _ = owned
    pid, pk = provider["provider_id"], model["model_pk"]
    audit_before = len(svc.list_audit(limit=500))

    # 读：provider/model/列表跨 Space 不可见
    with pytest.raises(NotFoundError):
        svc.get_provider(pid, space_id="space-b")
    with pytest.raises(NotFoundError):
        svc.get_model(pk, space_id="space-b")
    assert svc.list_models(space_id="space-b") == []
    assert svc.list_providers(space_id="space-b") == []

    # 改/删/建：全部中性 not_found
    for call in (
        lambda: svc.update_provider(pid, {"display_name": "被改"},
                                    space_id="space-b"),
        lambda: svc.delete_provider(pid, space_id="space-b"),
        lambda: svc.create_model(pid, "evil", space_id="space-b"),
        lambda: svc.update_model(pk, {"display_name": "被改"},
                                 space_id="space-b"),
        lambda: svc.delete_model(pk, space_id="space-b"),
        lambda: svc.set_global_default(pk, space_id="space-b"),
        lambda: svc.set_binding("agent-1", mode="independent",
                                default_model_pk=pk, space_id="space-b"),
    ):
        with pytest.raises(NotFoundError):
            call()

    # 零副作用：字段/模型/凭证/审计/全局默认/绑定全不变
    after = svc.get_provider(pid, space_id="space-a")
    assert after["display_name"] == "A 的供应商"
    assert after["credential"]["present"] is True
    assert svc.get_model(pk, space_id="space-a")["upstream_model_id"] == "gpt-a"
    assert len(svc.list_audit(limit=500)) == audit_before
    assert svc.get_global_default()["model_pk"] is None
    assert svc.get_binding("agent-1") is None
    account_id = after["accounts"][0]["account_id"]
    assert svc.fetch_credential(account_id, space_id="space-a") == CANARY


def test_same_space_write_and_default_fallback_resolve(svc, owned):
    provider, model, fallback = owned
    pid = provider["provider_id"]
    renamed = svc.update_provider(pid, {"display_name": "A 改名"},
                                  space_id="space-a")
    assert renamed["display_name"] == "A 改名"
    svc.set_global_default(model["model_pk"],
                           fallback_model_pk=fallback["model_pk"],
                           space_id="space-a")
    svc.set_binding("agent-1", mode="independent",
                    default_model_pk=model["model_pk"],
                    fallback_model_pk=fallback["model_pk"],
                    space_id="space-a")
    resolved = svc.resolve("agent-1", space_id="space-a")
    assert resolved["model_pk"] == model["model_pk"]
    assert resolved["fallback"]["model_pk"] == fallback["model_pk"]
    # public 视图永不含凭证原文/引用
    import json
    blob = json.dumps(renamed, ensure_ascii=False)
    assert CANARY not in blob and "credential_ref" not in blob


def test_owner_unscoped_unchanged(svc, owned):
    provider, model, _ = owned
    assert svc.get_provider(provider["provider_id"])["display_name"]
    svc.update_model(model["model_pk"], {"display_name": "owner 改"})
    assert svc.get_model(model["model_pk"])["display_name"] == "owner 改"


def test_subscription_presets_honest_not_configured():
    presets = {p["id"]: p for p in list_subscription_presets()}
    for pid in ("chatgpt", "claude", "gemini"):
        assert presets[pid]["requires_client_id"] is True
        assert presets[pid]["configured"] is False
        assert presets[pid]["connection_state"] == "not_configured"
    for pid in ("grok", "copilot", "qwen", "kimi", "glm"):
        assert presets[pid]["configured"] is False
        assert presets[pid]["connection_state"] == "pending_official"
        assert presets[pid]["fallback"] == "api_key"


@pytest.fixture()
def client(svc):
    model_hub_api._service = svc
    app = FastAPI()
    app.include_router(model_hub_api.router)
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal)
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    yield TestClient(app)
    model_hub_api._service = None


def test_api_cross_space_patch_delete_404_zero_side_effect(client, svc, owned):
    provider, model, _ = owned
    pid, pk = provider["provider_id"], model["model_pk"]
    r = client.patch(f"/api/v2/model-hub/providers/{pid}?space_id=space-b",
                     json={"display_name": "被改", "api_key": "evil-key"})
    assert r.status_code == 404, r.text
    r = client.delete(f"/api/v2/model-hub/providers/{pid}?space_id=space-b")
    assert r.status_code == 404, r.text
    r = client.patch(f"/api/v2/model-hub/models/{pk}?space_id=space-b",
                     json={"display_name": "被改"})
    assert r.status_code == 404, r.text
    r = client.delete(f"/api/v2/model-hub/models/{pk}?space_id=space-b")
    assert r.status_code == 404, r.text
    r = client.put("/api/v2/model-hub/global-default?space_id=space-b",
                   json={"model_pk": pk})
    assert r.status_code == 404, r.text

    after = svc.get_provider(pid, space_id="space-a")
    assert after["display_name"] == "A 的供应商"
    account_id = after["accounts"][0]["account_id"]
    assert svc.fetch_credential(account_id, space_id="space-a") == CANARY
    assert svc.get_global_default()["model_pk"] is None

    # 同 Space PATCH 正常；无 client_id 订阅发起诚实拒绝
    r = client.patch(f"/api/v2/model-hub/providers/{pid}?space_id=space-a",
                     json={"display_name": "A 改名"})
    assert r.status_code == 200, r.text
    r = client.post("/api/v2/model-hub/oauth/start", json={
        "preset_id": "chatgpt",
        "redirect_uri": "http://127.0.0.1:8765/cb"})
    assert r.status_code == 400, r.text
    assert r.json()["detail"]["error"]["code"] == "client_id_required"
    presets = client.get(
        "/api/v2/model-hub/subscription-presets").json()["presets"]
    chatgpt = {p["id"]: p for p in presets}["chatgpt"]
    assert chatgpt["configured"] is False
    assert chatgpt["connection_state"] == "not_configured"
