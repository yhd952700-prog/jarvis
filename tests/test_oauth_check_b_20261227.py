"""oauth-check-b guards: residual OAuth ambiguity/tamper shapes.

Preset+custom ambiguity must never silently send a refresh token
to a custom endpoint under a preset name; tampered pending/bundle/
store/transport shapes must fail closed neutrally, never crash or
echo secrets. Prior oauth/pkce judged surfaces not redone.
"""
import json
import time

import pytest

from src.model_hub import oauth as o

CUSTOM = {
    "name": "Evil", "authorization_url": "https://evil.example/auth",
    "token_url": "https://evil.example/token", "client_id": "cid",
    "scopes": ["openid"], "redirect_uri": "https://app.example/cb",
}


def custom(**kw):
    return o.custom_config_from_dict({**CUSTOM, **kw})


class Store:
    def __init__(self, raw=None):
        self.raw = raw
        self.saved = {}
        self.get_spaces = []

    def get(self, name, space_id=None):
        self.get_spaces.append(space_id)
        return self.raw

    def set(self, name, value, **kw):
        self.saved[name] = value
        self.raw = value

    def delete(self, name):
        return True


def test_preset_and_custom_ambiguity_refused():
    with pytest.raises(o.OAuthError):
        o.resolve_oauth_config(
            preset_id="chatgpt", custom=custom(), client_id="cid",
            redirect_uri="https://app.example/cb")
    with pytest.raises(o.OAuthError):
        o.config_from_stored({
            "preset_id": "chatgpt", "custom": CUSTOM,
            "client_id": "cid", "redirect_uri": "https://app.example/cb"})
    # custom + a different client_id/redirect is the same ambiguity
    with pytest.raises(o.OAuthError):
        o.resolve_oauth_config(custom=custom(), client_id="OTHER")
    with pytest.raises(o.OAuthError):
        o.resolve_oauth_config(
            custom=custom(), redirect_uri="https://other.example/cb")
    # identical echoes stay fine (gateway custom flow)
    cfg = o.resolve_oauth_config(
        custom=custom(), client_id="cid",
        redirect_uri="https://app.example/cb")
    assert cfg.client_id == "cid"


def test_custom_dict_extra_reserved_or_garbage_refused():
    for extra in ({"state": "x"}, {"Code_Challenge": "x"},
                  {"ok": {"secret": 1}}, [("a", "b")], "prompt=consent"):
        with pytest.raises(o.OAuthError):
            custom(extra_authorize_params=extra)


def test_refresh_tampered_bundle_raw_no_crash():
    calls = []

    def transport(*a, **k):
        calls.append(1)
        return o.HttpResponse(200, {"access_token": "at"})

    for raw in (123, {"refresh_token": "rt"}, ["x"], object()):
        with pytest.raises(o.OAuthError) as exc:
            o.refresh_token(
                custom=custom(), secret_store=Store(raw), secret_name="n",
                transport=transport, validate_target=None)
        assert exc.value.code == "no_refresh_token"
    assert calls == []


def test_transport_generic_error_neutral_no_secret_echo():
    def boom(*a, **k):
        raise RuntimeError("boom SECRET123 https://x.example/?key=abc")

    with pytest.raises(o.OAuthError) as exc:
        o.exchange_code(
            custom=custom(), code="code1", code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
            secret_store=Store(), secret_name="n", transport=boom,
            validate_target=None)
    assert exc.value.code == "network_error"
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(o.OAuthError) as exc:
        o.discover_oidc_config(
            "https://idp.example", transport=boom,
            validate_target=lambda u: None)
    assert exc.value.code == "network_error"
    assert "SECRET123" not in str(exc.value)


def test_client_secret_container_and_store_failures_neutral():
    calls = []

    def transport(*a, **k):
        calls.append((a, k))
        return o.HttpResponse(200, {"access_token": "at"})

    class ContainerSecret(Store):
        def get(self, name, space_id=None):
            return {"secret": "container"}

    with pytest.raises(o.OAuthError):
        o.exchange_code(
            custom=custom(client_secret_ref="ref1"), code="code1",
            code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", secret_store=ContainerSecret(),
            secret_name="n", transport=transport, validate_target=None)
    assert calls == []

    class BoomStore(Store):
        def get(self, name, space_id=None):
            raise RuntimeError("store SECRET123 down")

        def set(self, name, value, **kw):
            raise RuntimeError("store SECRET123 down")

    with pytest.raises(o.OAuthError) as exc:
        o.exchange_code(
            custom=custom(client_secret_ref="ref1"), code="code1",
            code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", secret_store=BoomStore(),
            secret_name="n", transport=transport, validate_target=None)
    assert "SECRET123" not in str(exc.value)
    assert calls == []

    with pytest.raises(o.OAuthError) as exc:
        o.exchange_code(
            custom=custom(), code="code1", code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
            secret_store=BoomStore(), secret_name="n",
            transport=transport, validate_target=None)
    assert "SECRET123" not in str(exc.value)


def test_ensure_fresh_refreshed_but_expired_not_returned():
    store = Store(json.dumps({
        "access_token": "old", "refresh_token": "rt",
        "expires_at": time.time() - 10}))
    real_set = store.set

    def tampering_set(name, value, **kw):
        bundle = json.loads(value)
        bundle["expires_at"] = time.time() - 5
        real_set(name, json.dumps(bundle))

    store.set = tampering_set

    def transport(*a, **k):
        return o.HttpResponse(
            200, {"access_token": "new", "expires_in": 3600})

    with pytest.raises(o.OAuthError) as exc:
        o.ensure_fresh_access_token(
            custom=custom(), secret_store=store, secret_name="n",
            transport=transport, validate_target=None)
    assert exc.value.code == "token_expired"
    assert o.bundle_expired({"expires_at": 1e308}, now=time.time()) is True


def test_scoped_get_garbage_space_never_repr_rides():
    class OwnStore(Store):
        def get_ownership(self, name):
            return {"space_id": {"secret": 1}}

    store = OwnStore()
    assert o._scoped_get(store, "n", None) is None
    assert store.get_spaces == [""]
    store2 = Store()
    assert o._scoped_get(store2, "n", {"secret": 1}) is None
    assert store2.get_spaces == []


def test_pending_prune_tampered_records_dropped():
    from src.gateway import model_hub_api as api

    now = time.time()
    api._pending_oauth.clear()
    api._pending_oauth.update({
        "bad1": "str", "bad2": {"created_at": None},
        "bad3": {"created_at": float("inf")},
        "bad4": {"created_at": now + 99999},
        "bad5": {"created_at": "garbage"},
        "good": {"created_at": now},
    })
    api._prune_pending(now)
    assert list(api._pending_oauth) == ["good"]
    api._pending_oauth.clear()


def test_bundle_raw_bounded_and_response_text_capped():
    huge = json.dumps({"access_token": "at", "pad": "x" * 2_000_000})
    assert o.parse_token_bundle(huge) is None
    assert o.parse_token_bundle(123) is None
    resp = o.HttpResponse(200, {}, "y" * 100_000)
    assert len(resp.text) <= 2000
