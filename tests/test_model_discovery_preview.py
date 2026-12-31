"""模型发现闭环测试：loopback 假上游真 HTTP（非真供应商联调）。

覆盖：保存前预览发现（四协议形状+鉴权方式）、失败真错误+手动兜底、
Key 不回显/不落库、SSRF 负测、只填 Key 时官方默认 Base/协议、
全局默认+备用保存与 resolve 继承。
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import model_hub_api
from src.model_hub.service import ModelHubService
from src.security.secret_store import InMemorySecretStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore

FAKE_KEY = "sk-FAKE-preview-key-987"


class _Upstream(BaseHTTPRequestHandler):
    """按路径模拟四协议 /models；记录鉴权头供断言（不记录 Key 原文断言外用途）。"""
    seen = []

    def do_GET(self):
        parsed = urlparse(self.path)
        type(self).seen.append({
            "path": parsed.path,
            "query": parse_qs(parsed.query),
            "authorization": self.headers.get("Authorization"),
            "x_api_key": self.headers.get("x-api-key"),
            "anthropic_version": self.headers.get("anthropic-version"),
        })
        auth = self.headers.get("Authorization") or ""
        if "bad-key" in auth or self.headers.get("x-api-key") == "bad-key":
            return self._json(401, {"error": {
                "message": f"Incorrect API key provided: {FAKE_KEY} bad-key",
                "type": "invalid_request_error"}})
        if parsed.path == "/v1/models":  # openai 形状
            return self._json(200, {"data": [
                {"id": "fake-gpt-a", "context_length": 128000},
                {"id": "fake-gpt-b"}]})
        if parsed.path == "/models":  # anthropic 形状（base 无 /v1 时 /v1/models 亦到此分支外）
            return self._json(200, {"data": [
                {"id": "fake-claude-a", "display_name": "Fake Claude A",
                 "max_input_tokens": 200000}]})
        if parsed.path == "/v1beta/models":  # gemini 形状
            return self._json(200, {"models": [
                {"name": "models/fake-gemini-a", "displayName": "Fake Gemini A",
                 "supportedGenerationMethods": ["generateContent",
                                                "streamGenerateContent"],
                 "inputTokenLimit": 1000000}]})
        if parsed.path == "/api/tags":  # ollama 形状
            return self._json(200, {"models": [{"name": "fake-llama:8b"}]})
        return self._json(404, {"error": {"message": "no such route"}})

    def _json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture()
def upstream():
    _Upstream.seen = []
    server = HTTPServer(("127.0.0.1", 0), _Upstream)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture()
def client(tmp_path):
    wb_db = str(tmp_path / "workbench.db")
    WorkbenchStore(wb_db).create_bot("alice", {"id": "agent-1", "name": "agent-1"})
    svc = ModelHubService(
        db_path=str(tmp_path / "mh.db"),
        secret_store=InMemorySecretStore(),
        agent_exists=WorkbenchAgentRegistry(wb_db).exists)
    model_hub_api._service = svc
    app = FastAPI()
    app.include_router(model_hub_api.router)
    from src.gateway.account_context import (AccountContext, _standalone_node,
                                             require_account_principal)
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    yield TestClient(app), svc
    model_hub_api._service = None
    svc.close()


def test_preview_openai_real_http_no_persist_no_echo(client, upstream):
    c, svc = client
    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "openai_compatible", "protocol": "openai_chat",
        "base_url": upstream + "/v1", "api_key": FAKE_KEY})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["error"] is None
    assert [m["upstream_model_id"] for m in body["models"]] == [
        "fake-gpt-a", "fake-gpt-b"]
    assert body["persisted"] == []
    # Key 不回显、不落库、不进 SecretStore
    assert FAKE_KEY not in r.text
    assert c.get("/api/v2/model-hub/providers").json()["providers"] == []
    assert svc._secrets.list() == []
    # 鉴权方式真到达上游
    assert _Upstream.seen[-1]["authorization"] == f"Bearer {FAKE_KEY}"
    assert _Upstream.seen[-1]["path"] == "/v1/models"


def test_preview_anthropic_and_gemini_and_ollama_shapes(client, upstream):
    c, _ = client
    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "anthropic", "base_url": upstream + "/v1",
        "api_key": FAKE_KEY})
    # anthropic base 带 /v1 → GET /v1/models（本假上游按 openai 形状回，
    # 解析器同为 data[].id）；鉴权头须是 x-api-key + version
    assert r.json()["error"] is None
    assert _Upstream.seen[-1]["x_api_key"] == FAKE_KEY
    assert _Upstream.seen[-1]["anthropic_version"] == "2023-06-01"

    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "google_gemini", "base_url": upstream,
        "api_key": FAKE_KEY})
    body = r.json()
    assert body["error"] is None, body
    assert body["models"][0]["upstream_model_id"] == "fake-gemini-a"
    assert body["models"][0]["capability_source"] == "provider"
    assert _Upstream.seen[-1]["path"] == "/v1beta/models"
    assert _Upstream.seen[-1]["query"].get("key") == [FAKE_KEY]
    assert FAKE_KEY not in r.text  # key 只进上游查询串，不回 UI

    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "ollama", "base_url": upstream})
    assert [m["upstream_model_id"] for m in r.json()["models"]] == ["fake-llama:8b"]


def test_preview_failure_true_error_redacted_then_manual_fallback(client, upstream):
    c, _ = client
    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "openai_compatible", "protocol": "openai_chat",
        "base_url": upstream + "/v1", "api_key": "bad-key"})
    body = r.json()
    assert body["models"] == []
    assert body["error"]["code"] == "unauthorized"
    assert "Incorrect API key" in body["error"]["message"]  # 上游真说明
    assert FAKE_KEY not in r.text
    assert "bad-key" not in body["error"]["message"]
    # 失败不建号；手动兜底：建号 + 手动 Model ID 仍可保存绑定
    assert c.get("/api/v2/model-hub/providers").json()["providers"] == []
    r = c.post("/api/v2/model-hub/providers", json={
        "display_name": "手动兜底", "adapter_type": "openai_compatible",
        "protocol": "openai_chat", "base_url": upstream + "/v1",
        "api_key": FAKE_KEY})
    pid = r.json()["provider_id"]
    assert FAKE_KEY not in r.text
    r = c.post(f"/api/v2/model-hub/providers/{pid}/models",
               json={"upstream_model_id": "manual-model-1"})
    assert r.status_code == 201 and r.json()["source"] == "manual"


def test_preview_ssrf_private_blocked_for_cloud_type(client):
    c, _ = client
    for base in ("http://10.0.0.5/v1", "http://192.168.1.9/v1",
                 "http://169.254.169.254/latest"):
        r = c.post("/api/v2/model-hub/discover-preview", json={
            "adapter_type": "openai", "protocol": "openai_chat",
            "base_url": base, "api_key": FAKE_KEY})
        assert r.json()["error"]["code"] == "ssrf_blocked", (base, r.text)
        assert FAKE_KEY not in r.text


def test_create_provider_defaults_when_only_key_filled(client):
    c, _ = client
    cases = [
        ("openai", "openai_chat", "https://api.openai.com/v1"),
        ("anthropic", "anthropic_messages", "https://api.anthropic.com"),
        ("google_gemini", "gemini_generate",
         "https://generativelanguage.googleapis.com"),
        ("openrouter", "openai_chat", "https://openrouter.ai/api/v1"),
        # Hughes 批准：DeepSeek 进常用列表，官方 OpenAI 兼容预置
        ("deepseek", "openai_chat", "https://api.deepseek.com"),
        ("ollama", "ollama", "http://127.0.0.1:11434"),
    ]
    for adapter, protocol, base in cases:
        r = c.post("/api/v2/model-hub/providers", json={
            "display_name": adapter, "adapter_type": adapter,
            "api_key": FAKE_KEY})
        assert r.status_code == 201, r.text
        assert r.json()["protocol"] == protocol
        assert r.json()["base_url"] == base
        assert FAKE_KEY not in r.text
    # 显式值不被默认覆盖
    r = c.post("/api/v2/model-hub/providers", json={
        "display_name": "x", "adapter_type": "openai",
        "protocol": "openai_chat", "base_url": "https://proxy.example.com/v1"})
    assert r.json()["base_url"] == "https://proxy.example.com/v1"


def test_global_default_and_fallback_saved_and_resolved(client, upstream):
    c, _ = client
    r = c.post("/api/v2/model-hub/providers", json={
        "display_name": "本地", "adapter_type": "ollama",
        "base_url": upstream, "auth_kind": "none"})
    pid = r.json()["provider_id"]
    c.post(f"/api/v2/model-hub/providers/{pid}/models",
           json={"upstream_model_id": "fake-llama:8b"})
    c.post(f"/api/v2/model-hub/providers/{pid}/models",
           json={"upstream_model_id": "fake-llama:70b"})
    models = c.get("/api/v2/model-hub/models").json()["models"]
    pk = {m["upstream_model_id"]: m["model_pk"] for m in models}

    # 备用与默认相同 → 明确拒绝
    r = c.put("/api/v2/model-hub/global-default", json={
        "model_pk": pk["fake-llama:8b"],
        "fallback_model_pk": pk["fake-llama:8b"]})
    assert r.status_code == 400

    r = c.put("/api/v2/model-hub/global-default", json={
        "model_pk": pk["fake-llama:8b"],
        "fallback_model_pk": pk["fake-llama:70b"]})
    assert r.status_code == 200, r.text
    assert r.json()["fallback_model_pk"] == pk["fake-llama:70b"]
    assert r.json()["fallback_model"]["upstream_model_id"] == "fake-llama:70b"

    # 只改默认（省略备用）→ 备用保持
    r = c.put("/api/v2/model-hub/global-default",
              json={"model_pk": pk["fake-llama:8b"]})
    assert r.json()["fallback_model_pk"] == pk["fake-llama:70b"]

    # 无员工绑定 → resolve 继承全局默认+全局备用
    r = c.get("/api/v2/agents/agent-1/model-resolve")
    assert r.json()["model_pk"] == pk["fake-llama:8b"]
    assert r.json()["fallback"]["upstream_model_id"] == "fake-llama:70b"
    assert r.json()["fallback_policy"] == "on_error"

    # 显式清除备用
    r = c.put("/api/v2/model-hub/global-default", json={
        "model_pk": pk["fake-llama:8b"], "fallback_model_pk": None})
    assert r.json()["fallback_model_pk"] is None
    r = c.get("/api/v2/agents/agent-1/model-resolve")
    assert r.json()["fallback"] is None


def test_deepseek_preview_save_and_global_default(client, upstream):
    """DeepSeek 全链（Hughes 批准）：discover-preview（假上游）→
    保存连接（只填 Key 时官方预置）→ 手动模型 → 设全局默认 → resolve。
    订阅区不含 DeepSeek（无官方订阅授权），只走 API Key。"""
    from src.model_hub.service import KNOWN_ADAPTER_TYPES, provider_defaults
    assert "deepseek" in KNOWN_ADAPTER_TYPES
    assert provider_defaults("deepseek") == (
        "openai_chat", "https://api.deepseek.com")
    c, _ = client
    # 预览发现：显式指向假上游（不打真实 DeepSeek），协议 openai_chat
    r = c.post("/api/v2/model-hub/discover-preview", json={
        "adapter_type": "deepseek", "protocol": "openai_chat",
        "base_url": upstream, "api_key": FAKE_KEY})
    assert r.status_code == 200, r.text
    assert r.json()["discovery_supported"] is True
    assert r.json()["error"] is None
    assert [m["upstream_model_id"] for m in r.json()["models"]]
    assert FAKE_KEY not in r.text
    # 保存连接：不填协议/Base → 官方预置补齐
    r = c.post("/api/v2/model-hub/providers", json={
        "display_name": "DeepSeek", "adapter_type": "deepseek",
        "api_key": FAKE_KEY})
    assert r.status_code == 201, r.text
    assert r.json()["protocol"] == "openai_chat"
    assert r.json()["base_url"] == "https://api.deepseek.com"
    assert r.json()["auth_kind"] == "api_key"
    assert FAKE_KEY not in r.text
    pid = r.json()["provider_id"]
    r = c.post(f"/api/v2/model-hub/providers/{pid}/models",
               json={"upstream_model_id": "deepseek-chat"})
    assert r.status_code == 201, r.text
    pk = r.json()["model_pk"]
    r = c.put("/api/v2/model-hub/global-default",
              json={"model_pk": pk})
    assert r.status_code == 200, r.text
    r = c.get("/api/v2/agents/agent-1/model-resolve")
    assert r.json()["model_pk"] == pk
    assert r.json()["protocol"] == "openai_chat"
    assert r.json()["base_url"] == "https://api.deepseek.com"
