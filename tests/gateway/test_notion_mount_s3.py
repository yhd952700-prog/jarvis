"""Notion 接线整机回归（Step 1 Notion 小建造，2026-12-02）。

钉住本轮接线：

* 连接入口账号面 ``POST /v1/connect-apps/accounts/{id}/connect-api-key``
  （API Key 型，不走 OAuth；旧单条目面 2026-12-23 已删）：提交时
  上游校验（GET users/me）实测；token 无效 → 400；
  管理面继续要求人类鉴权（无 bearer → 401）。
* 调用入口 ``GET /v1/connections/notion/search`` 与
  ``GET /v1/connections/notion/pages/{page_id}``（只读）：没接通
  时 409，不编数据；取页 404 按 404 回。
* 中心 token 接线：搜索/取页用的就是中心 notion token（适配器
  收到的 access_token 与 vault 里的一致）。

本文件用 ``get_app()`` 起整机（不是只挂路由的裸 FastAPI），验
挂载后的真实行为。全部 fake validator / fake 适配器 / 临时数据
目录，不用真实 Notion 账号、不发真实请求。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import _seed_full
from tests.auth_fixture import login_response


@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个测试一套独立路径（沿用回调挂载轮 _env 搭法）。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "JARVIS_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.db"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
            "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "JARVIS_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
            "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "JARVIS_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "JARVIS_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
            "JARVIS_DATA_DIR": str(base / "data"),
            "AUDIT_DB_PATH": str(base / "audit_store.db"),
            "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
            "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
            "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
            "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "0",
            "JARVIS_CONNECTION_CENTER_DB": str(base / "connection_center.db"),
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


@pytest.fixture(autouse=True)
def _reset_center_singleton():
    import src.gateway.connect_apps as cc_module

    cc_module.set_center(None)
    cc_module.set_service(None)
    yield
    cc_module.set_center(None)
    cc_module.set_service(None)


def _inject_center(monkeypatch, tmp_path, prefix="cc", verifier=True):
    """注入真中心（内存 vault）+ 账号服务，返回中心实例。"""
    import src.gateway.connect_apps as cc_module
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / f"{prefix}.db"), vault=InMemoryCredentialVault()
    )
    cc_module.set_center(center)
    cc_module.set_service(ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: verifier))
    return center


def _owner_headers(_env):
    """Owner bearer（沿用备份轮种子 + 登录模式）。"""
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app()) as client:
        login = login_response(principal="root1", secret=PASSWORD)
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _fake_validator_ok(token):
    return True


def _fake_validator_bad(token):
    return False


def _create_notion_account(client, headers):
    resp = client.post(
        "/v1/connect-apps/accounts",
        json={"service_id": "notion", "label": "notion"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["account_id"]


def _connect_notion_ok(client, headers):
    aid = _create_notion_account(client, headers)
    resp = client.post(
        f"/v1/connect-apps/accounts/{aid}/connect-api-key",
        json={"api_key": "ntn_fake-token"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("status") == "connected"
    return resp


def _fake_adapter_methods(monkeypatch, seen):
    """假适配器方法：确认收到中心 token，返回假页面/数据库。"""
    from src.integrations.notion_adapter import NotionAdapter

    def _fake_search_pages(self, query, page_size=100, start_cursor=None):
        seen["access_token"] = self.config.access_token
        seen["query"] = query
        return (
            [SimpleNamespace(id="page-1", title="Fake Page", url="https://notion.so/p1", archived=False)],
            None,
            False,
        )

    def _fake_search_databases(self, query, page_size=100, start_cursor=None):
        seen["access_token"] = self.config.access_token
        return (
            [SimpleNamespace(id="db-1", title="Fake DB", url="https://notion.so/d1", archived=False)],
            None,
            False,
        )

    def _fake_get_page(self, page_id):
        seen["access_token"] = self.config.access_token
        seen["page_id"] = page_id
        return SimpleNamespace(
            id=page_id, title="Fake Page", url="https://notion.so/p1",
            properties={"Name": "Fake"}, created_time="2026-01-01T00:00:00.000Z",
            last_edited_time="2026-01-02T00:00:00.000Z", archived=False,
        )

    monkeypatch.setattr(NotionAdapter, "search_pages", _fake_search_pages)
    monkeypatch.setattr(NotionAdapter, "search_databases", _fake_search_databases)
    monkeypatch.setattr(NotionAdapter, "get_page", _fake_get_page)


def test_notion_connect_no_bearer_returns_401(_env, monkeypatch, tmp_path):
    """管理面：无 bearer 调连接入口 → 401（挂载没削弱鉴权）。"""
    from src.gateway.main import get_app

    _env("n401")
    _inject_center(monkeypatch, tmp_path, "n401")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connect-apps/accounts/x/connect-api-key",
            json={"api_key": "ntn_fake-token"},
        )
    assert resp.status_code == 401, resp.text


def test_notion_connect_owner_bearer_valid_token_returns_200(_env, monkeypatch, tmp_path):
    """Owner bearer + validator 通过 → 200，vault 存 JSON，响应不见明文。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    center = _inject_center(monkeypatch, tmp_path, "n200")
    with TestClient(get_app()) as client:
        aid = _create_notion_account(client, headers)
        resp = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-api-key",
            json={"api_key": "ntn_fake-token"},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        resp2 = client.put(
            f"/v1/connect-apps/accounts/{aid}/visible-bots",
            json={"visible_bots": ["bot-a"]}, headers=headers)
        assert resp2.status_code == 200, resp2.text
    assert resp.json().get("status") == "connected"
    assert "ntn_fake-token" not in resp.text
    stored = json.loads(center.vault.get(resp.json()["credential_ref"]))
    assert stored["access_token"] == "ntn_fake-token"


def test_notion_connect_bad_token_returns_400(_env, monkeypatch, tmp_path):
    """validator 不通过 → 400，不存 token、不建条目。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    center = _inject_center(monkeypatch, tmp_path, "n400", verifier=False)
    with TestClient(get_app()) as client:
        aid = _create_notion_account(client, headers)
        resp = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-api-key",
            json={"api_key": "ntn_bad-token"},
            headers=headers,
        )
        got = client.get(f"/v1/connect-apps/accounts/{aid}",
                         headers=headers)
    assert resp.status_code == 400, resp.text
    assert got.json()["status"] == "invalid"
    assert not got.json().get("credential_ref")


def test_notion_search_not_connected_returns_409(_env, monkeypatch, tmp_path):
    """没接通时搜索 → 409，不编数据。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "n409")
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connections/notion/search", params={"query": "x"}, headers=headers
        )
        assert resp.status_code == 409, resp.text
        resp = client.get("/v1/connections/notion/pages/page-1", headers=headers)
        assert resp.status_code == 409, resp.text


def test_notion_search_uses_center_token(_env, monkeypatch, tmp_path):
    """接通后搜索 → 200，适配器收到的就是中心 token，返回假页面/数据库。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "nsearch")
    seen: dict = {}
    _fake_adapter_methods(monkeypatch, seen)
    with TestClient(get_app()) as client:
        _connect_notion_ok(client, headers)
        resp = client.get(
            "/v1/connections/notion/search", params={"query": "Fake"}, headers=headers
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "ok"
    assert body["pages"][0]["id"] == "page-1"
    assert body["databases"][0]["id"] == "db-1"
    assert seen.get("access_token") == "ntn_fake-token"
    assert seen.get("query") == "Fake"


def test_notion_get_page_uses_center_token(_env, monkeypatch, tmp_path):
    """接通后取页 → 200，标题/属性齐全，适配器收到中心 token。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "npage")
    seen: dict = {}
    _fake_adapter_methods(monkeypatch, seen)
    with TestClient(get_app()) as client:
        _connect_notion_ok(client, headers)
        resp = client.get("/v1/connections/notion/pages/page-1", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["id"] == "page-1" and body["title"] == "Fake Page"
    assert body["properties"] == {"Name": "Fake"}
    assert seen.get("access_token") == "ntn_fake-token"
    assert seen.get("page_id") == "page-1"


def test_notion_get_page_missing_returns_404(_env, monkeypatch, tmp_path):
    """取不存在/未分享的页 → 404（不是 502、不编数据）。"""
    from src.gateway.main import get_app
    from src.integrations.base_adapter import IntegrationError
    from src.integrations.notion_adapter import NotionAdapter

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "n404")

    def _fake_get_page_missing(self, page_id):
        raise IntegrationError("Object not found.", status_code=404)

    monkeypatch.setattr(NotionAdapter, "get_page", _fake_get_page_missing)
    with TestClient(get_app()) as client:
        _connect_notion_ok(client, headers)
        resp = client.get("/v1/connections/notion/pages/nope", headers=headers)
    assert resp.status_code == 404, resp.text
