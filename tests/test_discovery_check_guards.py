"""discovery-check guards: credential-bearing base_url refused,
oversized model lists capped before IPC (no sidecar crash)."""
from src.common.provider_value import base_url_or_none
from src.ai.model_discovery import _parse_models, fetch_model_list


def test_base_url_with_credentials_or_query_refused():
    assert base_url_or_none("https://user:pass@api.example.com/v1") is None
    assert base_url_or_none("https://api.example.com/v1?api_key=SECRET") is None
    assert base_url_or_none("https://api.example.com/v1#frag") is None
    assert base_url_or_none("https://api.example.com/v1") == "https://api.example.com/v1"


def test_fetch_refuses_credential_base_url_without_leaking():
    r = fetch_model_list("openai", "https://user:pass@api.example.com/v1", "sk-x")
    assert r["ok"] is False
    assert "pass" not in str(r)


def test_oversized_model_list_capped_not_crash():
    r = _parse_models("openai", {"data": [{"id": f"m{i}"} for i in range(20000)]})
    assert r is not None and 0 < len(r) <= 1000


# --- continuation b: model_hub discovery residual shapes ---

from src.model_hub.discovery import discover_models


class _Resp:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self.json_data = {"data": []} if json_data is None else json_data


def _transport(calls, resp=None):
    def send(method, url, headers=None, params=None, data=None, timeout=None):
        calls.append({"url": url, "headers": headers, "params": params,
                      "timeout": timeout})
        return resp if resp is not None else _Resp()
    return send


def test_hub_discovery_garbage_entry_never_crashes_or_sends():
    calls = []
    for kwargs in (
        {"protocol": ["openai_chat"], "base_url": "https://api.example.com"},
        {"protocol": {"token": "SECRET"}, "base_url": "https://api.example.com"},
        {"protocol": "openai_chat", "base_url": ["https://api.example.com"]},
        {"protocol": "openai_chat",
         "base_url": "https://user:pass@api.example.com/v1"},
        {"protocol": "openai_chat",
         "base_url": "https://api.example.com/v1?api_key=SECRET"},
    ):
        r = discover_models(validate_target=None,
                            transport=_transport(calls), **kwargs)
        assert r["models"] == [] and r["error"] is not None
        assert "SECRET" not in str(r) and "pass" not in str(r)
    assert calls == []


def test_hub_discovery_garbage_key_and_timeout_never_ride():
    calls = []
    r = discover_models(
        protocol="openai_chat", base_url="https://api.example.com",
        api_key=["SECRET"], timeout=float("nan"),
        validate_target=None, transport=_transport(calls))
    assert r["error"] is None
    assert "SECRET" not in str(calls)
    assert calls[0]["timeout"] == 10.0
    calls.clear()
    discover_models(
        protocol="openai_chat", base_url="https://api.example.com",
        api_key="k\r\nX-Evil: 1", validate_target=None,
        transport=_transport(calls))
    assert "X-Evil" not in str(calls)


def test_hub_discovery_parse_containers_capped_and_clean():
    payload = {"data": [
        {"id": ["SECRET"], "display_name": {"token": "SECRET"},
         "context_length": True},
        {"id": "m1", "display_name": ["x"], "context_length": -5},
        {"id": "m2", "context_length": 10 ** 30},
    ] + [{"id": f"x{i}"} for i in range(20000)]}
    r = discover_models(
        protocol="openai_chat", base_url="https://api.example.com",
        validate_target=None,
        transport=_transport([], _Resp(200, payload)))
    assert r["error"] is None
    assert 0 < len(r["models"]) <= 1000
    assert "SECRET" not in str(r["models"])
    by_id = {m["upstream_model_id"]: m for m in r["models"]}
    assert by_id["m1"]["display_name"] == "m1"
    assert by_id["m1"]["context_length"] is None
    assert by_id["m2"]["context_length"] is None


def test_hub_discovery_ollama_families_bare_string_not_vision():
    payload = {"models": [{"name": "m", "details": {"families": "eclipse"}}]}
    r = discover_models(
        protocol="ollama", base_url="http://127.0.0.1:11434",
        validate_target=None,
        transport=_transport([], _Resp(200, payload)))
    assert r["models"][0]["capabilities"]["vision"] is True
    assert r["models"][0]["capability_source"] == "unknown"


def test_hub_discovery_garbage_response_and_upstream_error_clean():
    r = discover_models(
        protocol="openai_chat", base_url="https://api.example.com",
        validate_target=None, transport=lambda *a, **k: object())
    assert r["models"] == [] and r["error"]["code"] == "network_error"
    r = discover_models(
        protocol="openai_chat", base_url="https://api.example.com",
        api_key="k", validate_target=None,
        transport=_transport([], _Resp(
            500, {"error": {"message": {"token": "SECRET"}}})))
    assert "SECRET" not in str(r)
