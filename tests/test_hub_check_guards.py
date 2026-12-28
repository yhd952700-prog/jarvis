"""hub-check guards: model hub runtime/oauth/weights shape judgement."""
import json

import pytest

from src.model_hub.oauth import (
    OAuthError, bundle_expired, config_from_stored,
    custom_config_from_dict, ensure_fresh_access_token,
    parse_token_bundle,
)
from src.model_hub.runtime import _provider_from_resolved, provider_for_agent
from src.model_hub.service import BindingInvalidError
from src.model_hub.weights import LocalWeightsManager


def test_is_mock_false_string_never_mock():
    with pytest.raises(BindingInvalidError):
        _provider_from_resolved(None, {
            "is_mock": "false", "upstream_model_id": "real",
            "protocol": "openai_chat", "auth_kind": "api_key",
            "account_id": None})


def test_resolved_containers_refused_not_repr():
    with pytest.raises(BindingInvalidError):
        _provider_from_resolved(None, {
            "is_mock": True, "upstream_model_id": ["x"]})
    with pytest.raises(BindingInvalidError):
        _provider_from_resolved(None, "banana")


def test_fallback_garbage_no_crash_primary_only():
    class Svc:
        def resolve(self, agent_id):
            return {"is_mock": True, "upstream_model_id": "m",
                    "fallback": "banana", "fallback_policy": "on_error"}
    provider = provider_for_agent("a", service=Svc())
    assert provider is not None


def test_token_bundle_shapes():
    assert parse_token_bundle(json.dumps(
        {"access_token": ["tok"]})) is None
    assert parse_token_bundle(json.dumps(
        {"access_token": "tok en"})) is None
    bundle = parse_token_bundle(json.dumps(
        {"access_token": "tok", "refresh_token": {"x": 1},
         "expires_at": "soon", "api_key": "leak"}))
    assert bundle == {"access_token": "tok"}


def test_ensure_token_container_refused():
    class Store:
        def get(self, name, space_id=None):
            return json.dumps({"access_token": ["tok"],
                               "expires_at": 9999999999})
        def set(self, name, value):
            pass
        def delete(self, name):
            return True
    with pytest.raises(OAuthError):
        ensure_fresh_access_token(secret_store=Store(), secret_name="x")


def test_bundle_expired_garbage_clock():
    assert bundle_expired({"expires_at": 1000}, now="x",
                          skew_seconds="x") is True
    assert bundle_expired({"expires_at": 1000}, now=0,
                          skew_seconds=-999999) is False


def test_oauth_config_shapes():
    with pytest.raises(OAuthError):
        custom_config_from_dict({"name": ["x"]})
    # oauth-check-b/h: garbage extra params refuse, never
    # silently dropped (config altered); this guard still
    # expected the pre-b drop behaviour.
    with pytest.raises(OAuthError):
        custom_config_from_dict({
            "name": "n", "authorization_url": "https://a.example/auth",
            "token_url": "https://a.example/token", "client_id": "cid",
            "scopes": "openid",
            "extra_authorize_params": {"a": "b", "bad": ["x"]}})
    cfg = custom_config_from_dict({
        "name": "n", "authorization_url": "https://a.example/auth",
        "token_url": "https://a.example/token", "client_id": "cid",
        "scopes": "openid",
        "extra_authorize_params": {"a": "b"}})
    assert cfg.scopes == ["openid"]
    assert cfg.extra_authorize_params == {"a": "b"}
    with pytest.raises(OAuthError):
        config_from_stored("banana")


def test_weights_public_whitelist(tmp_path):
    (tmp_path / "m.gguf").write_bytes(b"1234")
    mgr = LocalWeightsManager(root=str(tmp_path))
    row = {"id": ["x"], "filename": "m.gguf", "status": "banana",
           "size_bytes": "999", "sha256": ["h"],
           "source": {"kind": "download",
                      "url": "https://x.example/m?token=SECRET",
                      "api_key": "SECRET2"},
           "space_id": ["s"], "extra_secret": "SECRET3"}
    public = mgr._public(row)
    assert public["status"] == "missing"
    assert public["available"] is False
    assert "extra_secret" not in public
    assert "SECRET" not in json.dumps(public)
    assert public["id"] is None
    assert mgr._visible(row, ["s"]) is False
