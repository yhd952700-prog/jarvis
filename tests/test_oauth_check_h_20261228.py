"""oauth-check-h guards: encoded/entity/edge identities,
punctuation/encoded split secrets, discovery reserved query,
giant-int expiry crash, encoded traversal endpoint, scope
empty segments.

Probe-proven 2026-12-28 (temp-only, fake values): client_id/
secret_ref/secret_name accepted %61lice, alice%2fbob,
&#97;lice, alice:ads.txt, .alice/-alice/(alice)/_alice/a..b
beside the bare identities; extra_authorize_params and pending
custom accepted %73k-/&#115;k-/s,k- split secrets; discovery
returned an authorization_endpoint pre-loaded with evil
code_challenge/state; bundle_expired crashed OverflowError on
giant-int expires_at/now/skew; endpoint accepted encoded
dot-segment traversal; scopes accepted a//b and a..b.
"""
from src.common.oauth_value import (
    client_id_or_none, endpoint_text_or_none, extra_params_judged,
    pending_record_or_none, scopes_judged, secret_name_or_none,
    secret_ref_or_none,
)
from src.model_hub.oauth import (
    OAuthError, bundle_expired, discover_oidc_config,
)

FAKE = "a" * 24
VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"


def test_encoded_entity_edge_identities_refuse():
    for bad in ("%61lice", "alice%2fbob", "%2561lice", "&#97;lice",
                "alice&amp;bob", "alice:ads.txt", "conin$",
                ".alice", "-alice", "(alice)", "_alice", "a..b",
                "alice//bob"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert secret_name_or_none(bad) is None, bad
    assert client_id_or_none("urn:example:alice") == "urn:example:alice"
    assert client_id_or_none("my-client_1.example") == "my-client_1.example"
    assert client_id_or_none("123-abc.apps.googleusercontent.com")
    assert client_id_or_none("café-client") == "café-client"
    assert secret_name_or_none("oauth:my-idp") == "oauth:my-idp"


def test_split_encoded_secrets_refuse():
    for bad in ("%73k-" + FAKE, "&#115;k-" + FAKE, "s,k-" + FAKE,
                "ghp," + FAKE):
        assert extra_params_judged({"prompt": bad}) is None, bad
        record = {"verifier": VERIFIER, "created_at": 1000.0,
                  "custom": {"note": bad}}
        assert pending_record_or_none(record, 2000.0) is None, bad
    assert extra_params_judged(
        {"audience": "https://api.example.com/v1"}) is not None
    record = {"verifier": VERIFIER, "created_at": 1000.0,
              "custom": {"note": "hello, world"}}
    assert pending_record_or_none(record, 2000.0) is not None


def test_discovery_reserved_query_and_issuer_query_refuse():
    class Resp:
        status_code = 200
        json_data = {
            "issuer": "https://idp.example.com",
            "authorization_endpoint":
                "https://idp.example.com/authorize"
                "?code_challenge=evil&code_challenge_method=plain"
                "&state=evil",
            "token_endpoint": "https://idp.example.com/token",
            "response_types_supported": ["code"],
            "code_challenge_methods_supported": ["S256"],
        }
    for issuer in ("https://idp.example.com",
                   "https://idp.example.com?x=1"):
        try:
            discover_oidc_config(
                issuer, transport=lambda *a, **k: Resp(),
                validate_target=lambda u: None)
        except OAuthError:
            pass
        else:
            raise AssertionError(issuer)


def test_bundle_expired_giant_ints_fail_closed():
    assert bundle_expired({"expires_at": 10 ** 400}, now=1000.0) is True
    assert bundle_expired({"expires_at": 2000}, now=10 ** 400) is True
    assert bundle_expired(
        {"expires_at": 2000}, now=1000.0,
        skew_seconds=10 ** 400) is True
    assert bundle_expired({"expires_at": 2000}, now=1000.0) is False


def test_endpoint_encoded_traversal_refuses():
    for bad in ("https://example.com/%2e%2e/admin",
                "https://example.com/..%2fadmin",
                "https://example.com/%252e%252e/admin",
                "https://example.com/a/%2e%2e/b"):
        assert endpoint_text_or_none(bad) is None, bad
    assert endpoint_text_or_none("https://example.com/v1") is not None
    assert endpoint_text_or_none(
        "https://example.com/100%25") is not None


def test_scope_empty_segments_refuse():
    assert scopes_judged(["a//b"]) is None
    assert scopes_judged(["a..b"]) is None
    assert scopes_judged(["https://api.example.com/read"]) is not None
    assert scopes_judged(["openid", "profile"]) == ["openid", "profile"]
