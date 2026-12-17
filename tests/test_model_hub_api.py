"""Model Hub API 集成测试：真实 HTTP 假上游（loopback Ollama 形状）+ TestClient。"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import model_hub_api
from src.model_hub.service import ModelHubService
from src.security.secret_store import InMemorySecretStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore


class _Upstream(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/tags":
            body = json.dumps({"models": [
                {"name": "llama-test:8b", "details": {"families": ["llama"]}},
                {"name": "vision-test:7b", "details": {"families": ["clip"]}},
            ]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture()
def client(tmp_path):
    # W1: 权威注册表里建真实 Bot 行，绑定写入才合法。
    wb_db = str(tmp_path / "workbench.db")
    WorkbenchStore(wb_db).create_bot(
        "alice", {"id": "agent-1", "name": "agent-1"})
    svc = ModelHubService(
        db_path=str(tmp_path / "mh.db"),
        secret_store=InMemorySecretStore(),
        agent_exists=WorkbenchAgentRegistry(wb_db).exists)
    model_hub_api._service = svc
    app = FastAPI()
    app.include_router(model_hub_api.router)
    # fullaudit-F3: 端点带账号门控，裸路由测试注入根账号上下文
    # （等价零账号本地会话）。
    from src.gateway.account_context import (AccountContext,
                                             _standalone_node,
                                             require_account_principal)
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    yield TestClient(app)
    model_hub_api._service = None
    svc.close()


@pytest.fixture()
def upstream():
    server = HTTPServer(("127.0.0.1", 0), _Upstream)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def test_full_flow_discover_bind_resolve(client, upstream):
    r = client.post("/api/v2/model-hub/providers", json={
        "display_name": "本地Ollama", "adapter_type": "ollama",
        "protocol": "ollama", "base_url": upstream, "auth_kind": "none"})
    assert r.status_code == 201, r.text
    pid = r.json()["provider_id"]
    assert r.json()["status"] == "not_connected"

    r = client.post(f"/api/v2/model-hub/providers/{pid}/test-connection")
    assert r.json()["ok"] is True and r.json()["model_count"] == 2
    assert client.get(f"/api/v2/model-hub/providers/{pid}").json()["status"] == "connected"

    r = client.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert r.json()["error"] is None
    assert len(r.json()["persisted"]) == 2
    # 幂等：再次发现不重复建
    r2 = client.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert r2.json()["persisted"] == []

    models = client.get("/api/v2/model-hub/models").json()["models"]
    assert len(models) == 2
    pk = models[0]["model_pk"]

    client.put("/api/v2/model-hub/global-default", json={"model_pk": pk})
    r = client.put("/api/v2/agents/agent-1/model-binding", json={
        "mode": "independent", "default_model_pk": pk,
        "fallback_model_pk": models[1]["model_pk"]})
    assert r.status_code == 200, r.text
    r = client.get("/api/v2/agents/agent-1/model-resolve")
    assert r.json()["model_pk"] == pk
    assert r.json()["source_label"].startswith("本地·")


def test_api_key_write_only_and_presets(client):
    r = client.post("/api/v2/model-hub/providers", json={
        "display_name": "我的OpenAI", "adapter_type": "openai",
        "base_url": "https://api.example.com/v1",
        "api_key": "sk-FAKE-test-key-123"})
    assert r.status_code == 201
    assert "sk-FAKE-test-key-123" not in r.text and '"api_key":' not in r.text
    assert r.json()["credential"]["present"] is True

    presets = client.get("/api/v2/model-hub/subscription-presets").json()
    ids = {p["id"]: p for p in presets["presets"]}
    assert ids["chatgpt"]["supported"] is True
    assert ids["grok"]["supported"] is False
    assert presets["custom_oauth_supported"] is True

    # pending 预设强行授权被诚实拒绝
    r = client.post("/api/v2/model-hub/oauth/start",
                    json={"preset_id": "grok", "client_id": "x",
                          "redirect_uri": "http://127.0.0.1:8765/cb"})
    assert r.status_code == 400
    # 自定义 OAuth 可发起
    r = client.post("/api/v2/model-hub/oauth/start", json={
        "custom": {"name": "我的订阅",
                   "authorization_url": "https://auth.example.com/authorize",
                   "token_url": "https://auth.example.com/token",
                   "client_id": "cid", "scopes": ["openid"],
                   "redirect_uri": "http://127.0.0.1:8765/cb"}})
    assert r.status_code == 200, r.text
    assert "code_challenge" in r.json()["authorization_url"]


def test_resolve_no_model_is_200_empty_not_400(client):
    """realfix2-C: 无全局默认/无绑定是正常空状态，200 {resolved:false}，
    页面打开员工详情不再 console 400；不假装有模型。"""
    r = client.get("/api/v2/agents/agent-1/model-resolve")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["resolved"] is False
    assert body["model_pk"] is None
    assert body["code"] == "no_model_configured"
    assert body["message"]
