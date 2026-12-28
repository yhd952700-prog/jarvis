"""oauth-check-c guards: exact/secret/duplicate-key residual shapes."""
import pytest

from src.common import oauth_value as ov
from src.model_hub import oauth as o

SECRET = "sk-proj-" + "A" * 40
CHALLENGE = "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


class EvilStr(str):
    def strip(self, *a):
        return SECRET


class EvilList(list):
    def __iter__(self):
        return iter(["openid", SECRET])

    def __len__(self):
        return 1


class EvilDict(dict):
    def get(self, k, d=None):
        return SECRET if k == "access_token" else d


class EvilFloat(float):
    def __float__(self):
        return 1.0


def cfg(**kw):
    d = dict(name="x", authorization_url="https://idp.example.com/auth",
             token_url="https://idp.example.com/token", client_id="id",
             scopes=["openid"], redirect_uri="https://app.example.com/cb")
    d.update(kw)
    return o.CustomOAuthConfig(**d)


class Store:
    def __init__(self):
        self.d = {}

    def get(self, n, space_id=None):
        return self.d.get(n)

    def set(self, n, v):
        self.d[n] = v

    def delete(self, n):
        return True


def test_evil_subclass_hooks_never_manufacture_secret():
    assert ov.client_id_or_none(EvilStr("good-id")) is None
    assert ov.opaque_or_none(EvilStr("state123"), 512) is None
    assert ov.scopes_judged(EvilList(["openid"])) is None
    assert ov.extra_params_judged(EvilDict({"a": "b"})) is None
    assert ov.token_payload_judged(EvilDict()) is None
    assert ov.timeout_or_none(EvilFloat(float("inf"))) is None
    assert ov.pending_created_or_none(EvilFloat(1e20), 1700000000.0) is None
    assert o.HttpResponse(200, {}, EvilStr("x" * 3000)).text == ""


def test_secret_shaped_identity_fields_refused():
    assert ov.oauth_label_or_none(SECRET, 80) is None
    assert ov.client_id_or_none(SECRET) is None
    assert ov.secret_name_or_none(SECRET) is None
    assert ov.extra_params_judged({"a": SECRET}) is None
    assert ov.scopes_judged([SECRET]) is None
    assert SECRET not in ov.error_message_or_default("fail " + SECRET)
    for kw in (dict(name=SECRET), dict(client_id=SECRET),
               dict(client_secret_ref=SECRET),
               dict(redirect_uri="https://app.example.com/cb?api_key=" + SECRET),
               dict(authorization_url="https://idp.example.com/auth?api_key=" + SECRET),
               dict(token_url="https://idp.example.com/token?api_key=" + SECRET),
               dict(extra_authorize_params={"a": SECRET})):
        with pytest.raises(o.OAuthError):
            o.validate_custom_oauth_config(cfg(**kw))


def test_duplicate_key_bundle_never_swaps_token():
    assert o.parse_token_bundle(
        '{"access_token":"good-token-1","access_token":"' + SECRET + '"}') is None
    assert o.parse_token_bundle(
        '{"access_token":"tok-123456","expires_at":NaN}') is None
    store = Store()
    store.d["n"] = '{"refresh_token":"good-refresh","refresh_token":"' + SECRET + '"}'
    seen = {}

    def tr(m, u, **kw):
        seen.update(kw.get("data") or {})
        return o.HttpResponse(200, {"access_token": "tok-123456"})

    with pytest.raises(o.OAuthError):
        o.refresh_token(custom=cfg(), secret_store=store, secret_name="n",
                        transport=tr, validate_target=lambda u: None)
    assert seen == {}


def test_evil_config_property_and_resp_dict_refused():
    class EvilCfg(o.CustomOAuthConfig):
        @property
        def client_id(self):
            return SECRET

        @client_id.setter
        def client_id(self, v):
            pass

    evil = EvilCfg(name="x", authorization_url="https://idp.example.com/auth",
                   token_url="https://idp.example.com/token", client_id="id",
                   scopes=["openid"], redirect_uri="https://app.example.com/cb")
    # instance-dict reading: the property-manufactured secret
    # never rides; the swallowed stored id fails closed.
    with pytest.raises(o.OAuthError):
        o.validate_custom_oauth_config(evil)

    def tr(m, u, **kw):
        return o.HttpResponse(200, EvilDict())

    with pytest.raises(o.OAuthError):
        o.exchange_code(custom=cfg(), code="code123", code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
                        secret_store=Store(), secret_name="n", transport=tr,
                        validate_target=lambda u: None)


def test_discovery_secret_endpoint_and_scope_refused():
    def tr(m, u, **kw):
        return o.HttpResponse(200, {
            "issuer": "https://idp.example.com",
            "authorization_endpoint": "https://idp.example.com/auth?api_key=" + SECRET,
            "token_endpoint": "https://idp.example.com/token",
            "response_types_supported": ["code"],
            "code_challenge_methods_supported": ["S256"],
            "scopes_supported": [SECRET, "openid"]})

    with pytest.raises(o.OAuthError):
        o.discover_oidc_config("https://idp.example.com", transport=tr,
                               validate_target=lambda u: None)
    assert ov.discovery_scopes_cleaned([SECRET, "openid"]) == ["openid"]


def test_pending_record_tamper_fails_closed():
    now = 1700000000.0
    good = {"verifier": "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", "created_at": now, "preset_id": "chatgpt",
            "custom": None, "client_id": "id",
            "redirect_uri": "https://app.example.com/cb",
            "display_name": "x", "base_url": None, "protocol": None,
            "ownership": None}
    assert ov.pending_record_or_none(good, now)["preset_id"] == "chatgpt"
    assert ov.pending_record_or_none({"created_at": now}, now) is None
    assert ov.pending_record_or_none(EvilDict(good), now) is None
    assert ov.pending_record_or_none({**good, "display_name": SECRET}, now) is None
    assert ov.pending_record_or_none({**good, "custom": ["x"]}, now) is None


def test_normal_flow_still_works():
    url = o.build_authorization_url(custom=cfg(), state="state123",
                                    code_challenge=CHALLENGE)
    assert "state=state123" in url and SECRET not in url
    store = Store()

    def tr(m, u, **kw):
        return o.HttpResponse(200, {"access_token": "tok-123456",
                                    "refresh_token": "ref-123456",
                                    "token_type": "Bearer", "expires_in": 3600})

    result = o.exchange_code(custom=cfg(), code="code123",
                             code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", secret_store=store,
                             secret_name="n", transport=tr,
                             validate_target=lambda u: None)
    assert result["ok"] and result["has_refresh_token"]
    assert o.parse_token_bundle(store.d["n"])["access_token"] == "tok-123456"
