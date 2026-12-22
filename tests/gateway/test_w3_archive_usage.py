"""W3 验收补齐：员工编辑/软归档/恢复真接口 + 用量按员工归组。

- PATCH /v1/workbench/bots/{id} 资料真写（名称/职责/部门/avatar_id/
  parent_agent_id/memory_scope，校验口径与创建一致）；
- POST /bots/{id}/archive 须 confirm + data_handling=retain（数据保留
  语义），未确认/要求删数据 422；归档后列表默认隐藏、
  include_archived=true 带回、restore 原样恢复，数据不删；
- 预建贾维斯不可归档；跨账号归档/恢复 404；
- 暂停真状态注入 Bot 列表（pause 后 list paused=true，resume 后 false）；
- 用量 summary：workbench-{bot_id} 会话行按员工归组（by_bot.source=
  workbench_session），空账本诚实 0。

全部独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import WorkbenchStore, _reset_workbench_store
from tests.auth_fixture import login_response, register_response

PASSWORD = "w3-test-password-123"


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "w3-archive-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(base / "workbench.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
        "JARVIS_ACCOUNT_USAGE_DB": str(base / "usage.sqlite3"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.kernels.identity as identity_module
    from src.gateway import account_usage

    monkeypatch.setattr(identity_module, "_global_manager", None)
    account_usage._initialised.clear()
    _reset_workbench_store()
    yield values
    _reset_workbench_store()
    account_usage._initialised.clear()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, principal: str = "boss") -> dict[str, str]:
    response = register_response(principal=principal, password=PASSWORD)
    assert response.status_code == 200, response.text
    login = login_response(principal=principal, secret=PASSWORD)
    assert login.status_code == 200, login.text
    return _bearer(login.json()["access_token"])


def _create(client: TestClient, headers: dict, **fields) -> dict:
    fields.setdefault("name", "小衡")
    fields.setdefault("job", "市场研究员")
    response = client.post("/v1/workbench/bots", json=fields, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["bot"]


# --------------------------------------------------------------------------- #
# 存储层
# --------------------------------------------------------------------------- #


def test_store_archive_hides_by_default_and_restores(store):
    bot = store.create_bot("alice", {"name": "小衡", "job": "研究员"})
    assert bot["archived"] is False
    archived = store.set_bot_archived(["alice"], bot["id"], True)
    assert archived["archived"] is True
    assert archived["archived_at"]
    assert store.list_bots(["alice"]) == []
    included = store.list_bots(["alice"], include_archived=True)
    assert [b["id"] for b in included] == [bot["id"]]
    # 跨账号不可见：归档/恢复返回 None，什么都不动。
    assert store.set_bot_archived(["bob"], bot["id"], False) is None
    restored = store.set_bot_archived(["alice"], bot["id"], False)
    assert restored["archived"] is False
    assert restored["archived_at"] == ""
    assert [b["id"] for b in store.list_bots(["alice"])] == [bot["id"]]


# --------------------------------------------------------------------------- #
# 网关层：编辑真写
# --------------------------------------------------------------------------- #


def test_gateway_patch_employee_profile(client):
    headers = _register(client)
    boss_bot = _create(client, headers, name="主管")
    bot = _create(
        client, headers, department="增长", avatar_id="jarvis-family-13"
    )
    response = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={
            "name": "小衡改名",
            "job": "高级研究员",
            "idea": "负责东南亚竞品调研",
            "department": "产品部",
            "avatar_id": "jarvis-family-14",
            "parent_agent_id": boss_bot["id"],
            "memory_scope": "department",
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    saved = response.json()["bot"]
    assert saved["name"] == "小衡改名"
    assert saved["job"] == "高级研究员"
    assert saved["idea"] == "负责东南亚竞品调研"
    assert saved["department"] == "产品部"
    assert saved["avatar_id"] == "jarvis-family-14"
    assert saved["parent_agent_id"] == boss_bot["id"]
    assert saved["memory_scope"] == "department"
    # 列表读回同值（组织图同源）。
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    row = next(b for b in listed if b["id"] == bot["id"])
    assert row["name"] == "小衡改名"
    assert row["parent_agent_id"] == boss_bot["id"]
    # 非法 avatar 与创建同口径 422，原值不动。
    bad = client.patch(
        f"/v1/workbench/bots/{bot['id']}",
        json={"avatar_id": "jarvis-family-99"},
        headers=headers,
    )
    assert bad.status_code == 422
    row = client.get(
        f"/v1/workbench/bots/{bot['id']}", headers=headers
    ).json()["bot"]
    assert row["avatar_id"] == "jarvis-family-14"


# --------------------------------------------------------------------------- #
# 网关层：归档/恢复
# --------------------------------------------------------------------------- #


def test_gateway_archive_requires_confirmation_and_retain(client):
    headers = _register(client)
    bot = _create(client, headers)
    # 未确认 422。
    response = client.post(
        f"/v1/workbench/bots/{bot['id']}/archive", json={}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["code"] == "archive_confirmation_required"
    # 要求删数据 422（归档不删数据）。
    response = client.post(
        f"/v1/workbench/bots/{bot['id']}/archive",
        json={"confirm": True, "data_handling": "delete"},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["code"] == "archive_data_handling_unsupported"
    # 仍在列表（两次拒绝都没生效）。
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    assert bot["id"] in {b["id"] for b in listed}


def test_gateway_archive_hides_and_restore_brings_back(client):
    headers = _register(client)
    bot = _create(client, headers, department="增长")
    response = client.post(
        f"/v1/workbench/bots/{bot['id']}/archive",
        json={"confirm": True, "data_handling": "retain"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["bot"]["archived"] is True
    assert response.json()["data_handling"] == "retain"
    # 默认列表隐藏；include_archived 带回且 archived_count 对得上。
    body = client.get("/v1/workbench/bots", headers=headers).json()
    assert bot["id"] not in {b["id"] for b in body["bots"]}
    body = client.get(
        "/v1/workbench/bots?include_archived=true", headers=headers
    ).json()
    row = next(b for b in body["bots"] if b["id"] == bot["id"])
    assert row["archived"] is True
    assert body["archived_count"] == 1
    # 数据保留：单查仍在、字段原样。
    got = client.get(
        f"/v1/workbench/bots/{bot['id']}", headers=headers
    ).json()["bot"]
    assert got["department"] == "增长"
    # 恢复原样回列表。
    response = client.post(
        f"/v1/workbench/bots/{bot['id']}/restore", json={}, headers=headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["bot"]["archived"] is False
    body = client.get("/v1/workbench/bots", headers=headers).json()
    assert bot["id"] in {b["id"] for b in body["bots"]}
    assert body["archived_count"] == 0


def test_gateway_archive_prebuilt_jarvis_and_unknown_404(client):
    headers = _register(client)
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    # Hughes 定版：无系统预建 Bot，初始列表为空；旧预建行 id
    # 归档应与不存在 Bot 同口径 404，绝不假装有预建行可归档。
    assert listed == []
    response = client.post(
        "/v1/workbench/bots/jarvis-bot-legacy/archive",
        json={"confirm": True, "data_handling": "retain"},
        headers=headers,
    )
    assert response.status_code == 404
    response = client.post(
        "/v1/workbench/bots/bot-nonexistent/archive",
        json={"confirm": True, "data_handling": "retain"},
        headers=headers,
    )
    assert response.status_code == 404
    response = client.post(
        "/v1/workbench/bots/bot-nonexistent/restore",
        json={},
        headers=headers,
    )
    assert response.status_code == 404


# --------------------------------------------------------------------------- #
# 网关层：暂停真状态注入列表
# --------------------------------------------------------------------------- #


def test_gateway_pause_state_injected_into_bot_list(client):
    headers = _register(client)
    bot = _create(client, headers)
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    assert next(b for b in listed if b["id"] == bot["id"])["paused"] is False
    response = client.post(
        f"/api/v2/agents/{bot['id']}/pause", json={}, headers=headers
    )
    assert response.status_code == 200, response.text
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    assert next(b for b in listed if b["id"] == bot["id"])["paused"] is True
    response = client.post(
        f"/api/v2/agents/{bot['id']}/resume", json={}, headers=headers
    )
    assert response.status_code == 200, response.text
    listed = client.get("/v1/workbench/bots", headers=headers).json()["bots"]
    assert next(b for b in listed if b["id"] == bot["id"])["paused"] is False


# --------------------------------------------------------------------------- #
# 用量：按员工归组 + 空账本
# --------------------------------------------------------------------------- #


def test_usage_summary_groups_workbench_session_by_employee(client):
    headers = _register(client)
    bot = _create(client, headers)
    # 空账本诚实 0。
    body = client.get("/v1/usage/summary?days=30", headers=headers).json()
    assert body["calls"] == 0
    assert body["by_bot"] == []
    from src.gateway import account_usage

    assert account_usage.record_usage(
        actor="boss",
        key_owner="boss",
        model="deepseek-chat",
        tokens_in=120,
        tokens_out=30,
        session_id=f"workbench-{bot['id']}",
        correlation_id="w3-usage-1",
        estimated=False,
    )
    body = client.get("/v1/usage/summary?days=30", headers=headers).json()
    assert body["calls"] == 1
    assert body["tokens_in"] == 120
    assert body["tokens_out"] == 30
    by_bot = {entry["bot_id"]: entry for entry in body["by_bot"]}
    assert by_bot[bot["id"]]["calls"] == 1
    assert by_bot[bot["id"]]["source"] == "workbench_session"
    assert by_bot[bot["id"]]["total_tokens"] == 150
    models = {entry["model"]: entry for entry in body["by_model"]}
    assert models["deepseek-chat"]["calls"] == 1


def test_env_proxy_for_honors_no_proxy_and_loopback(monkeypatch):
    """发现/OAuth 出站代理：环境代理生效、回环与 NO_PROXY 绕过。"""
    from src.model_hub.oauth import _env_proxy_for

    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:3128")
    monkeypatch.setenv("https_proxy", "http://proxy.example:3128")
    monkeypatch.setenv("NO_PROXY", "localhost,127.0.0.1,internal.example")
    monkeypatch.setenv("no_proxy", "localhost,127.0.0.1,internal.example")
    assert _env_proxy_for("https://api.deepseek.com/v1/models") == (
        "http://proxy.example:3128"
    )
    assert _env_proxy_for("http://127.0.0.1:11434/api/tags") is None
    assert _env_proxy_for("https://internal.example/v1/models") is None


def test_model_hub_runtime_bridge_builds_real_provider(tmp_path):
    """W3 桥：全局默认/员工绑定 -> 真实 provider（未配置回 None）。"""
    from src.ai.providers import MockProvider, OpenAIProvider
    from src.model_hub import ModelHubService, ModelHubStore
    from src.model_hub.runtime import provider_for_agent
    from src.security.secret_store import InMemorySecretStore
    from src.workbench.agent_registry import WorkbenchAgentRegistry
    from src.workbench.store import WorkbenchStore

    wb_db = str(tmp_path / "workbench.db")
    WorkbenchStore(wb_db).create_bot(
        "alice", {"id": "agent-w3", "name": "小衡"}
    )
    registry = WorkbenchAgentRegistry(wb_db)
    svc = ModelHubService(
        store=ModelHubStore(str(tmp_path / "model_hub.db")),
        secret_store=InMemorySecretStore(),
        agent_exists=registry.exists,
    )
    try:
        # 未配置：None，聊天回落旧配置链。
        assert provider_for_agent("agent-w3", service=svc) is None
        provider = svc.create_provider(
            display_name="DeepSeek",
            adapter_type="openai_compatible",
            protocol="openai_chat",
            base_url="https://api.deepseek.com/v1",
            auth_kind="api_key",
            api_key="w3-bridge-test-key",
        )
        model = svc.create_model(provider["provider_id"], "deepseek-flash")
        svc.set_global_default(model["model_pk"])
        built = provider_for_agent("agent-w3", service=svc)
        assert isinstance(built, OpenAIProvider)
        assert not isinstance(built, MockProvider)
        assert built.model == "deepseek-flash"
        assert built.base_url == "https://api.deepseek.com/v1"
        assert built.model_config_id == model["model_pk"]
    finally:
        svc.close()
