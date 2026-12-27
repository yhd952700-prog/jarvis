"""Model Hub OAuth + 模型发现/连接测试：全用假 Key + 假 transport，无真实网络。"""
from __future__ import annotations

import hashlib
import base64
import json
from urllib.parse import parse_qs, urlparse

import pytest

from model_hub.discovery import discover_models
from model_hub.discovery import test_connection as check_connection
from model_hub.oauth import (
    CustomOAuthConfig,
    HttpResponse,
    OAuthError,
    OAuthUnsupportedError,
    TransportTimeout,
    build_authorization_url,
    code_challenge_s256,
    exchange_code,
    generate_code_verifier,
    generate_state,
    get_subscription_preset,
    list_subscription_presets,
    refresh_token,
    validate_custom_oauth_config,
)

FAKE_KEY = "sk-test-FAKEKEY-do-not-leak-0123456789"
NO_VALIDATE = None  # 假 transport 场景显式跳过 SSRF 校验


class FakeTransport:
    """记录请求并按预置响应返回的假 HTTP transport。"""

    def __init__(self, response=None, exc=None):
        self.response = response or HttpResponse(200, {})
        self.exc = exc
        self.calls = []

    def __call__(self, method, url, *, headers=None, params=None, data=None, timeout=10.0):
        self.calls.append(
            {"method": method, "url": url, "headers": headers or {},
             "params": params, "data": data, "timeout": timeout}
        )
        if self.exc is not None:
            raise self.exc
        return self.response


class FakeSecretStore:
    def __init__(self):
        self.data = {}

    def get(self, name):
        return self.data.get(name)

    def set(self, name, value):
        self.data[name] = value

    def delete(self, name):
        return self.data.pop(name, None) is not None


def custom_config(**overrides):
    base = dict(
        name="My IdP",
        authorization_url="https://idp.example.com/oauth/authorize",
        token_url="https://idp.example.com/oauth/token",
        client_id="client-123",
        scopes=["openid", "profile"],
        redirect_uri="http://127.0.0.1:8765/callback",
    )
    base.update(overrides)
    return CustomOAuthConfig(**base)


# ---------------------------------------------------------------------------
# 预设诚实态
# ---------------------------------------------------------------------------


def test_official_presets_supported_pending_honest():
    presets = {p["id"]: p for p in list_subscription_presets()}
    # b20 audit: only ChatGPT has an official third-party
    # subscription flow; Claude/Gemini joined pending_official.
    assert presets["chatgpt"]["status"] == "official_oauth"
    assert presets["chatgpt"]["supported"] is True
    for pid in ("claude", "gemini", "grok", "copilot", "qwen", "kimi", "glm"):
        assert presets[pid]["status"] == "pending_official"
        assert presets[pid]["supported"] is False
        assert presets[pid]["fallback"] == "api_key"
        assert "API Key" in presets[pid]["message"]


def test_pending_preset_refuses_with_api_key_fallback():
    with pytest.raises(OAuthUnsupportedError) as err:
        build_authorization_url(
            preset_id="grok",
            client_id="anything",
            redirect_uri="http://127.0.0.1:8765/cb",
            state=generate_state(),
            code_challenge=code_challenge_s256(generate_code_verifier()),
        )
    assert err.value.code == "pending_official"
    assert err.value.fallback == "api_key"
    assert "API Key" in err.value.message


def test_official_preset_requires_own_client_id():
    with pytest.raises(OAuthError) as err:
        build_authorization_url(
            preset_id="chatgpt",
            redirect_uri="http://127.0.0.1:8765/cb",
            state="s",
            code_challenge="c",
        )
    assert err.value.code == "client_id_required"


# ---------------------------------------------------------------------------
# PKCE + 授权 URL
# ---------------------------------------------------------------------------


def test_pkce_s256_matches_rfc7636_vector():
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert code_challenge_s256(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    generated = generate_code_verifier()
    assert 43 <= len(generated) <= 128
    expected = base64.urlsafe_b64encode(
        hashlib.sha256(generated.encode()).digest()
    ).rstrip(b"=").decode()
    assert code_challenge_s256(generated) == expected
    assert generate_state() != generate_state()


def test_build_authorization_url_custom_and_gemini():
    verifier = generate_code_verifier()
    url = build_authorization_url(
        custom=custom_config(), state="state-xyz",
        code_challenge=code_challenge_s256(verifier),
    )
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    assert parsed.netloc == "idp.example.com"
    assert qs["response_type"] == ["code"]
    assert qs["client_id"] == ["client-123"]
    assert qs["redirect_uri"] == ["http://127.0.0.1:8765/callback"]
    assert qs["scope"] == ["openid profile"]
    assert qs["state"] == ["state-xyz"]
    assert qs["code_challenge_method"] == ["S256"]
    assert qs["code_challenge"] == [code_challenge_s256(verifier)]

    gemini = build_authorization_url(
        preset_id="gemini", client_id="g-client",
        redirect_uri="http://127.0.0.1:8765/cb", state="s",
        code_challenge=code_challenge_s256(verifier),
    )
    gqs = parse_qs(urlparse(gemini).query)
    assert urlparse(gemini).netloc == "accounts.google.com"
    assert gqs["access_type"] == ["offline"]


# ---------------------------------------------------------------------------
# 自定义 OAuth 校验
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "overrides",
    [
        {"authorization_url": "http://idp.example.com/authorize"},  # 非 https
        {"token_url": "http://192.168.1.10:9000/token"},  # token 端点 http 仅 loopback 字面量
        {"redirect_uri": "http://evil.example.com/cb"},  # 回调 http 仅 loopback
        {"authorization_url": "https://user:pass@idp.example.com/authorize"},
        {"client_id": "  "},
        {"name": ""},
        {"scopes": []},
        {"scopes": ["openid profile"]},  # scope 内不许空格
        {"token_url": "not-a-url"},
    ],
)
def test_custom_oauth_validation_rejects(overrides):
    with pytest.raises(OAuthError) as err:
        validate_custom_oauth_config(custom_config(**overrides))
    assert err.value.code == "invalid_config"


def test_custom_oauth_loopback_callback_allowed():
    cfg = validate_custom_oauth_config(
        custom_config(redirect_uri="http://127.0.0.1:54321/oauth/callback")
    )
    assert cfg.redirect_uri.startswith("http://127.0.0.1")


# ---------------------------------------------------------------------------
# code exchange / refresh：token 只进 SecretStore，不回显
# ---------------------------------------------------------------------------


def test_exchange_code_stores_token_without_echo():
    store = FakeSecretStore()
    transport = FakeTransport(HttpResponse(200, {
        "access_token": "at-FAKE-secret-value",
        "refresh_token": "rt-FAKE-secret-value",
        "token_type": "Bearer",
        "expires_in": 3600,
        "scope": "openid profile",
    }))
    result = exchange_code(
        custom=custom_config(), code="auth-code-FAKE",
        code_verifier="verifier-FAKE-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", secret_store=store,
        secret_name="oauth:my-idp", transport=transport,
        validate_target=NO_VALIDATE,
    )
    assert result["ok"] is True
    assert result["has_refresh_token"] is True
    blob = json.dumps(result)
    assert "at-FAKE" not in blob and "rt-FAKE" not in blob
    assert "auth-code-FAKE" not in blob and "verifier-FAKE-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" not in blob
    stored = json.loads(store.get("oauth:my-idp"))
    assert stored["access_token"] == "at-FAKE-secret-value"
    sent = transport.calls[0]
    assert sent["method"] == "POST"
    assert sent["data"]["grant_type"] == "authorization_code"
    assert sent["data"]["code_verifier"] == "verifier-FAKE-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"


def test_exchange_code_failure_sanitized():
    transport = FakeTransport(HttpResponse(400, {"error": "invalid_grant"}))
    with pytest.raises(OAuthError) as err:
        exchange_code(
            custom=custom_config(), code="auth-code-FAKE",
            code_verifier="verifier-FAKE-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", secret_store=FakeSecretStore(),
            secret_name="oauth:x", transport=transport,
            validate_target=NO_VALIDATE,
        )
    assert err.value.code == "token_exchange_failed"
    assert "invalid_grant" in err.value.message
    assert "auth-code-FAKE" not in str(err.value)
    assert "verifier-FAKE-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" not in str(err.value)


def test_refresh_token_rotates_and_keeps_old_when_not_returned():
    store = FakeSecretStore()
    store.set("oauth:x", json.dumps(
        {"access_token": "at-old", "refresh_token": "rt-FAKE-old"}))
    transport = FakeTransport(HttpResponse(200, {
        "access_token": "at-new-FAKE", "expires_in": 1800}))
    result = refresh_token(
        custom=custom_config(), secret_store=store, secret_name="oauth:x",
        transport=transport, validate_target=NO_VALIDATE,
    )
    assert result["ok"] is True and result["has_refresh_token"] is True
    assert "at-new-FAKE" not in json.dumps(result)
    stored = json.loads(store.get("oauth:x"))
    assert stored["access_token"] == "at-new-FAKE"
    assert stored["refresh_token"] == "rt-FAKE-old"  # 未轮换时保留旧 refresh
    assert transport.calls[0]["data"]["grant_type"] == "refresh_token"


def test_refresh_without_stored_token_errors():
    with pytest.raises(OAuthError) as err:
        refresh_token(
            custom=custom_config(), secret_store=FakeSecretStore(),
            secret_name="oauth:missing", transport=FakeTransport(),
            validate_target=NO_VALIDATE,
        )
    assert err.value.code == "no_refresh_token"


def test_token_endpoint_ssrf_blocked_by_default_validator():
    cfg = custom_config(token_url="https://169.254.169.254/latest/meta-data")
    transport = FakeTransport()
    with pytest.raises(OAuthError) as err:
        exchange_code(
            custom=cfg, code="c", code_verifier="v" * 43,
            secret_store=FakeSecretStore(), secret_name="oauth:x",
            transport=transport,  # 默认 validate_target = net_guard
        )
    assert err.value.code == "ssrf_blocked"
    assert transport.calls == []  # 请求根本没发出去


# ---------------------------------------------------------------------------
# 四协议发现解析
# ---------------------------------------------------------------------------


def test_discover_openai_chat():
    transport = FakeTransport(HttpResponse(200, {"data": [
        {"id": "gpt-x", "object": "model"},
        {"id": "gpt-y", "context_length": 128000},
    ]}))
    result = discover_models(
        protocol="openai_chat", base_url="https://api.example.com/v1",
        api_key=FAKE_KEY, transport=transport, validate_target=NO_VALIDATE,
    )
    assert result["error"] is None and result["discovery_supported"] is True
    assert [m["upstream_model_id"] for m in result["models"]] == ["gpt-x", "gpt-y"]
    assert result["models"][1]["context_length"] == 128000
    assert result["models"][0]["capability_source"] == "unknown"
    assert all(result["models"][0]["capabilities"].values())
    call = transport.calls[0]
    assert call["url"] == "https://api.example.com/v1/models"
    assert call["headers"]["Authorization"] == f"Bearer {FAKE_KEY}"
    assert FAKE_KEY not in json.dumps(result)


def test_discover_anthropic_messages():
    transport = FakeTransport(HttpResponse(200, {"data": [
        {"id": "claude-x", "display_name": "Claude X", "max_input_tokens": 200000},
    ]}))
    result = discover_models(
        protocol="anthropic_messages", base_url="https://api.anthropic.example.com",
        api_key=FAKE_KEY, transport=transport, validate_target=NO_VALIDATE,
    )
    model = result["models"][0]
    assert model["upstream_model_id"] == "claude-x"
    assert model["display_name"] == "Claude X"
    assert model["context_length"] == 200000
    call = transport.calls[0]
    assert call["url"] == "https://api.anthropic.example.com/v1/models"
    assert call["headers"]["x-api-key"] == FAKE_KEY
    assert call["headers"]["anthropic-version"] == "2023-06-01"
    assert FAKE_KEY not in json.dumps(result)


def test_discover_gemini_generate_key_not_leaked():
    transport = FakeTransport(HttpResponse(200, {"models": [
        {"name": "models/gemini-x", "displayName": "Gemini X",
         "inputTokenLimit": 1048576,
         "supportedGenerationMethods": ["generateContent", "streamGenerateContent"]},
        {"name": "models/embed-y", "displayName": "Embed Y",
         "supportedGenerationMethods": ["embedContent"]},
    ]}))
    result = discover_models(
        protocol="gemini_generate",
        base_url="https://generativelanguage.example.com",
        api_key=FAKE_KEY, transport=transport, validate_target=NO_VALIDATE,
    )
    assert [m["upstream_model_id"] for m in result["models"]] == ["gemini-x", "embed-y"]
    assert result["models"][0]["context_length"] == 1048576
    assert result["models"][0]["capability_source"] == "provider"
    assert result["models"][0]["capabilities"]["streaming"] is True
    assert result["models"][1]["capabilities"]["text"] is False
    call = transport.calls[0]
    assert call["url"] == "https://generativelanguage.example.com/v1beta/models"
    assert call["params"] == {"key": FAKE_KEY}  # Key 只进查询串
    assert FAKE_KEY not in json.dumps(result)


def test_discover_ollama_local_loopback_allowed():
    transport = FakeTransport(HttpResponse(200, {"models": [
        {"name": "llama-x:latest", "details": {"families": ["llama"]}},
        {"name": "llava-y:latest", "details": {"families": ["llama", "clip"]}},
    ]}))
    # 默认 SSRF 校验 + 本地类型：loopback 应放行（不走 DNS）。
    result = discover_models(
        protocol="ollama", base_url="http://127.0.0.1:11434",
        transport=transport,
    )
    assert result["error"] is None
    assert [m["upstream_model_id"] for m in result["models"]] == [
        "llama-x:latest", "llava-y:latest"]
    assert result["models"][0]["capabilities"]["vision"] is False
    assert result["models"][1]["capabilities"]["vision"] is True
    assert transport.calls[0]["url"] == "http://127.0.0.1:11434/api/tags"


def test_discover_unsupported_protocol_honest():
    result = discover_models(
        protocol="cohere_chat", base_url="https://api.example.com",
        api_key=FAKE_KEY, transport=FakeTransport(), validate_target=NO_VALIDATE,
    )
    assert result["discovery_supported"] is False
    assert result["models"] == []
    assert result["error"]["code"] == "discovery_unsupported"


# ---------------------------------------------------------------------------
# 连接测试：401/403/404/超时/SSRF，Key 不出现在返回值
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "status,code",
    [(401, "unauthorized"), (403, "forbidden"), (404, "not_found"),
     (429, "rate_limited"), (500, "upstream_error")],
)
def test_test_connection_http_errors(status, code):
    transport = FakeTransport(HttpResponse(status, {"error": "nope"}))
    result = check_connection(
        protocol="openai_chat", base_url="https://api.example.com/v1",
        api_key=FAKE_KEY, transport=transport, validate_target=NO_VALIDATE,
    )
    assert result["ok"] is False
    assert result["error"]["code"] == code
    assert FAKE_KEY not in json.dumps(result)


def test_test_connection_ok_and_timeout():
    ok = check_connection(
        protocol="openai_chat", base_url="https://api.example.com/v1",
        api_key=FAKE_KEY,
        transport=FakeTransport(HttpResponse(200, {"data": [{"id": "m1"}]})),
        validate_target=NO_VALIDATE,
    )
    assert ok == {"ok": True, "discovery_supported": True,
                  "model_count": 1, "error": None}

    timed_out = check_connection(
        protocol="gemini_generate", base_url="https://gl.example.com",
        api_key=FAKE_KEY,
        transport=FakeTransport(exc=TransportTimeout("boom " + FAKE_KEY)),
        validate_target=NO_VALIDATE,
    )
    assert timed_out["ok"] is False
    assert timed_out["error"]["code"] == "timeout"
    assert FAKE_KEY not in json.dumps(timed_out)  # 异常原文不透传


def test_private_endpoint_only_for_local_types():
    transport = FakeTransport(HttpResponse(200, {"data": []}))
    blocked = check_connection(
        protocol="openai_chat", base_url="http://192.168.1.10:8000/v1",
        api_key=FAKE_KEY, provider_type="openai", transport=transport,
        validate_target=NO_VALIDATE,  # 即便跳过 net_guard，私网字面量仍拒
    )
    assert blocked["ok"] is False
    assert blocked["error"]["code"] == "ssrf_blocked"
    assert transport.calls == []

    allowed = check_connection(
        protocol="openai_chat", base_url="http://127.0.0.1:1234/v1",
        provider_type="lm_studio",
        transport=FakeTransport(HttpResponse(200, {"data": [{"id": "local-m"}]})),
    )  # 默认 net_guard + 本地类型 loopback 放行
    assert allowed["ok"] is True and allowed["model_count"] == 1


def test_metadata_endpoint_blocked_by_default_validator():
    transport = FakeTransport()
    result = check_connection(
        protocol="openai_chat", base_url="https://169.254.169.254/v1",
        api_key=FAKE_KEY, transport=transport,
    )
    assert result["ok"] is False
    assert result["error"]["code"] == "ssrf_blocked"
    assert transport.calls == []
    assert FAKE_KEY not in json.dumps(result)


def test_preset_lookup_unknown():
    with pytest.raises(OAuthError):
        get_subscription_preset("nope")
