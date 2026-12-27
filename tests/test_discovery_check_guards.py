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
