"""R6 收尾修复批 C 线：C-1613 local_model_missing 显式降级态。

覆盖（最小显式降级态的三面 + 已有半面的回归）：
1. discover：Ollama 在跑但零模型 -> reason == "local_model_missing"（不再是
   unsupported），文案含拉取动作；非空仍 ok；其他厂商空列表仍 unsupported。
2. 网关 GET /api/v2/model-hub/catalog/local：缺失态 payload 形态（reason / degraded /
   count 0 真值、人话 message/action、不露错误码）；可用态 reason 空、
   degraded 假、count 真值。
3. 敏感任务 hold 回归（S3-3 全矩阵见 tests/ai/test_sensitive_routing_s3_3.py，
   这里只钉 C-1613 这一态）：RUNNING_NO_MODEL 时停手上报、绝不走云端。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


# --------------------------------------------------------------------------- #
# 1. discover 映射（src/ai/model_discovery.py）
# --------------------------------------------------------------------------- #
class _FakeUpstreamResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


def _patch_upstream(monkeypatch, response):
    import src.ai.model_discovery as discovery

    def _fake_get(method, url, **kwargs):
        # requests 已退役：跟 http_request（httpx 单出口）契约。
        assert method == "GET"
        return response

    monkeypatch.setattr(discovery, "http_request", _fake_get)
    # 目标校验由网关层单测单独覆盖；这里避免测试依赖外网 DNS。
    monkeypatch.setattr(discovery, "assert_safe_runtime_target", lambda *a, **k: None)


def test_ollama_empty_list_is_local_model_missing(monkeypatch):
    from src.ai.model_discovery import fetch_model_list

    _patch_upstream(monkeypatch, _FakeUpstreamResponse(200, {"models": []}))
    result = fetch_model_list("ollama", "http://127.0.0.1:11434")
    assert result["ok"] is False
    assert result["reason"] == "local_model_missing"
    assert "ollama pull" in result["detail"]
    assert "手填" in result["detail"]
    assert result["manual"] is True
    assert result["models"] == []


def test_ollama_nonempty_list_still_ok(monkeypatch):
    from src.ai.model_discovery import fetch_model_list

    _patch_upstream(
        monkeypatch,
        _FakeUpstreamResponse(200, {"models": [{"name": "qwen2.5:3b"}]}),
    )
    result = fetch_model_list("ollama", "http://127.0.0.1:11434")
    assert result["ok"] is True
    assert result["models"] == ["qwen2.5:3b"]


def test_other_provider_empty_list_still_unsupported(monkeypatch):
    """非 ollama 厂商的空列表仍走 unsupported（C-1613 只改本地态）。"""
    from src.ai.model_discovery import fetch_model_list

    _patch_upstream(monkeypatch, _FakeUpstreamResponse(200, {"data": []}))
    result = fetch_model_list("openai", "http://127.0.0.1:1234/v1")
    assert result["ok"] is False
    assert result["reason"] == "unsupported"


# --------------------------------------------------------------------------- #
# 2. 网关 GET /api/v2/model-hub/catalog/local（src/gateway/models.py）
# --------------------------------------------------------------------------- #
@pytest.fixture
def client(monkeypatch, tmp_path):
    """隔离身份库后启动真实 app（与 tests/test_gateway_models_api.py 同款）。"""
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json"))
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _probe(state, models=()):
    from src.ai import sensitive_routing as sr

    return lambda: sr.OllamaStatus(state, tuple(models))


def _reader_headers():
    """读态只需登录（与 GET catalog 同口径：未登录 401，见下）。"""
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject="model-reader", roles=[], metadata={"kind": "human"}
    )
    return {"Authorization": f"Bearer {token}"}


def test_local_status_requires_auth(monkeypatch, client):
    """未登录 -> 401（与 GET catalog 同口径；控制台登录后才调此口）。"""
    response = client.get("/api/v2/model-hub/catalog/local")
    assert response.status_code == 401


def test_local_status_missing_state(monkeypatch, client):
    """服务在跑、零模型 -> 显式降级态：reason 机器码 + count 0 真值 + 人话。"""
    from src.ai import sensitive_routing as sr

    monkeypatch.setattr(sr, "probe_ollama", _probe(sr.OllamaState.RUNNING_NO_MODEL))
    response = client.get("/api/v2/model-hub/catalog/local", headers=_reader_headers())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "running_no_model"
    assert body["reason"] == "local_model_missing"
    assert body["degraded"] is True
    assert body["available"] is False
    assert body["count"] == 0
    assert body["models"] == []
    assert body["message"] and "本地模型" in body["message"]
    assert body["action"] and "拉取" in body["action"]
    assert "code" not in str(body).lower()


def test_local_status_available_state(monkeypatch, client):
    """有本地模型 -> 非降级：reason 空、degraded 假、count 真值。"""
    from src.ai import sensitive_routing as sr

    monkeypatch.setattr(
        sr, "probe_ollama", _probe(sr.OllamaState.AVAILABLE, ("qwen2.5:3b",))
    )
    response = client.get("/api/v2/model-hub/catalog/local", headers=_reader_headers())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "available"
    assert body["reason"] == ""
    assert body["degraded"] is False
    assert body["available"] is True
    assert body["count"] == 1
    assert body["models"] == ["qwen2.5:3b"]


def test_discover_ollama_empty_returns_local_model_missing(monkeypatch, client):
    """端到端：POST /api/v2/model-hub/catalog/discover 走同一映射（经网关审计行，不测日志）。"""
    from src.security import get_jwt_handler

    _patch_upstream(monkeypatch, _FakeUpstreamResponse(200, {"models": []}))
    token, _ = get_jwt_handler().create_token(
        subject="model-admin", roles=["admin"], metadata={"kind": "human"}
    )
    response = client.post(
        "/api/v2/model-hub/catalog/discover",
        json={"provider": "ollama", "base_url": "http://127.0.0.1:11434"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is False
    assert body["reason"] == "local_model_missing"


# --------------------------------------------------------------------------- #
# 3. 敏感任务 hold 回归（C-1613 态：RUNNING_NO_MODEL）
# --------------------------------------------------------------------------- #
def test_sensitive_task_held_on_running_no_model(monkeypatch):
    from src.ai import model_router as mr
    from src.ai import sensitive_routing as sr

    sr.clear_audit()
    cloud_calls = {"n": 0}

    def _cloud(*a, **k):
        cloud_calls["n"] += 1
        return object()

    monkeypatch.setattr(mr, "_chat_provider_chain", _cloud)
    monkeypatch.setattr(mr, "resolve_light_first_chain", _cloud)
    monkeypatch.setattr(mr, "route_task_from_store", _cloud)
    monkeypatch.setattr(mr, "resolve_provider", _cloud)
    status = sr.OllamaStatus(sr.OllamaState.RUNNING_NO_MODEL)
    with pytest.raises(sr.SensitiveTaskHeldError) as exc:
        mr.provider_for_task(
            "chat", sensitivity="sensitive", ollama_probe=lambda: status
        )
    assert cloud_calls["n"] == 0
    assert exc.value.status == "sensitive_pending_local_model"
    assert "不会改走云端" in exc.value.message
    assert sr.audit_records()[-1]["event"] == "sensitive_task_held"
    assert sr.audit_records()[-1]["ollama_state"] == "running_no_model"
