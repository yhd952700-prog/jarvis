"""oauth-check guards: OAuth shape judgement sole authority.

Direct-constructed configs, authorization URL state/PKCE, token
endpoint payloads and OIDC discovery documents must never crash
on containers, repr-ride garbage into URLs/messages, split a bare
scope string into characters, or store a container access_token
as a credential. Shapes only; hub/preset/proxy judgement not redone.
"""
import json

import pytest

from src.model_hub import oauth as o


def cfg(**kw):
    d = dict(
        name="x", authorization_url="https://idp.example/auth",
        token_url="https://idp.example/token", client_id="cid",
        scopes=["openid"], redirect_uri="http://127.0.0.1:8765/cb")
    d.update(kw)
    return o.CustomOAuthConfig(**d)


class Store:
    def __init__(self):
        self.d = {}

    def get(self, name, space_id=None):
        return self.d.get(name)

    def set(self, name, value):
        self.d[name] = value

    def delete(self, name):
        return self.d.pop(name, None) is not None


def test_config_direct_garbage_refused_not_crash():
    for bad in (cfg(name=["x"]), cfg(client_id=["cid"]),
                cfg(name="x\x00y"), cfg(client_id="ci\x00d"),
                cfg(scopes="openid"), cfg(scopes=["openid", "openid"]),
                cfg(extra_authorize_params=[("a", "b")]),
                cfg(extra_authorize_params={123: "b"}),
                cfg(extra_authorize_params={"a": "b\r\nInjected: 1"}),
                cfg(client_secret_ref="ref\x00x")):
        with pytest.raises(o.OAuthError):
            o.validate_custom_oauth_config(bad)


def test_config_scopes_tuple_copied_no_alias():
    scopes = ["openid"]
    extra = {"prompt": "consent"}
    config = o.validate_custom_oauth_config(
        cfg(scopes=tuple(scopes), extra_authorize_params=extra))
    assert config.scopes == ["openid"]
    scopes.append("evil")
    extra["state"] = "evil"
    assert config.scopes == ["openid"]
    assert "state" not in config.extra_authorize_params


def test_build_url_state_challenge_containers_refused():
    for state, challenge in ((["s"], "c" * 43), ("s\r\nx", "c" * 43),
                             ("s" * 43, {"c": 1}), ("s" * 43, "c c")):
        with pytest.raises(o.OAuthError):
            o.build_authorization_url(
                custom=cfg(), state=state, code_challenge=challenge)


def test_preset_client_id_and_issuer_containers_refused():
    with pytest.raises(o.OAuthError):
        o.resolve_oauth_config(
            preset_id="chatgpt", client_id=["x"],
            redirect_uri="http://127.0.0.1/cb")
    with pytest.raises(o.OAuthError):
        o.discover_oidc_config(
            ["https://idp.example"],
            transport=lambda *a, **k: o.HttpResponse(200, {}))


def _exchange(payload, **kw):
    store, calls = Store(), []

    def transport(*a, **k):
        calls.append((a, k))
        return o.HttpResponse(200, payload)

    args = dict(custom=cfg(), code="code123", code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
                secret_store=store, secret_name="s1",
                transport=transport, validate_target=lambda u: None)
    args.update(kw)
    return o.exchange_code(**args), store, calls


def test_token_payload_container_access_never_stored():
    for payload in ({"access_token": ["tok"]}, {"access_token": 12345},
                    {"access_token": True}, {"access_token": "a b"}):
        with pytest.raises(o.OAuthError):
            _exchange(payload)


def test_token_payload_garbage_fields_cleaned():
    result, store, _ = _exchange({
        "access_token": "tok", "token_type": {"x": 1},
        "scope": ["openid"], "refresh_token": 123})
    assert result["token_type"] == "Bearer"
    assert result["scope"] == "openid"
    assert result["has_refresh_token"] is False
    bundle = json.loads(store.d["s1"])
    assert bundle["access_token"] == "tok"
    assert bundle["refresh_token"] is None


def test_exchange_garbage_inputs_zero_transport():
    calls = []

    def transport(*a, **k):
        calls.append(1)
        return o.HttpResponse(200, {"access_token": "tok"})

    for kw in (dict(code=["c"]), dict(code="c\r\nx"),
               dict(code_verifier=["v" * 43]),
               dict(secret_name=["s"]), dict(secret_name=""),
               dict(timeout="x"), dict(timeout=float("nan"))):
        args = dict(custom=cfg(), code="code123",
                    code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", secret_store=Store(),
                    secret_name="s1", transport=transport,
                    validate_target=lambda u: None)
        args.update(kw)
        with pytest.raises(o.OAuthError):
            o.exchange_code(**args)
    assert calls == []


def _discover(doc, status=200):
    return o.discover_oidc_config(
        "https://idp.example",
        transport=lambda *a, **k: o.HttpResponse(status, doc),
        validate_target=lambda u: None)


_BASE = {"issuer": "https://idp.example",
         "authorization_endpoint": "https://idp.example/auth",
         "token_endpoint": "https://idp.example/token"}


def test_discovery_bare_string_declarations_refused():
    with pytest.raises(o.OAuthError):
        _discover({**_BASE, "response_types_supported": "code"})
    with pytest.raises(o.OAuthError):
        _discover({**_BASE, "code_challenge_methods_supported": "S256"})
    with pytest.raises(o.OAuthError):
        _discover({**_BASE, "issuer": ["https://idp.example"]})


def test_discovery_scopes_cleaned_and_status_no_repr():
    out = _discover({**_BASE, "scopes_supported": [
        "x" * 5000, "a\r\nb", "openid", "openid", 123, "profile"]})
    assert out["scopes_supported"] == ["openid", "profile"]
    with pytest.raises(o.OAuthError) as err:
        _discover({}, status=["200"])
    assert "['200']" not in err.value.message


def test_oauth_error_containers_judged():
    err = o.OAuthError(["c"], {"m": 1})
    assert isinstance(err.code, str) and err.code
    assert isinstance(err.message, str) and err.message
    assert "['c']" not in err.message
