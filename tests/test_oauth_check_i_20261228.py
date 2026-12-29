"""oauth-check-i guards: variant/injection identities, leet
reserved params, encoded shadow keys, leet/QP secret labels,
variant endpoint traversal, encoded declaration vocabulary.

Probe-proven 2026-12-28 (temp-only, fake values): client_id
accepted alice⁄bob / agent∶alice / alice;bob / alice|bob /
alice=20bob / subject:alice / Khmer-filler beside the bare
identities; extra_authorize_params accepted st@te /
code_ch@llenge reserved spellings and leet/QP secret values;
known_fields/discovery accepted access=5ftoken /
access&#95;token shadow keys and foo/f=6fo duplicates;
endpoint accepted vault。example.com host and 。。/ ..;/
..⁄ traversal; declared_list accepted c&#111;de / S&#50;56
beside code/S256; token scope rode read;write; opaque
accepted filler-only state.
"""
from src.common.oauth_value import (
    authorize_url_has_reserved_query, client_id_or_none,
    declared_list_or_none, discovery_doc_or_none,
    endpoint_text_or_none, error_message_or_default,
    extra_params_judged, known_fields_or_none, opaque_or_none,
    secret_name_or_none, secret_ref_or_none, token_payload_judged,
)

FAKE = "a" * 24


def test_variant_injection_identities_refuse():
    for bad in ("alice⁄bob", "agent∶alice", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob",
                "alice#bob", "alice=20bob", "alice。bob",
                "alice‐bob", "subject:alice", "login:alice",
                "chief:alice", "alice\u17b4bob"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert secret_name_or_none(bad) is None, bad
    assert client_id_or_none("urn:example:alice") == "urn:example:alice"
    assert client_id_or_none("my-client_1.example") is not None
    assert client_id_or_none("café-client") == "café-client"
    assert secret_name_or_none("oauth:my-idp") == "oauth:my-idp"


def test_leet_reserved_params_refuse():
    for bad in ("st@te", "code_ch@llenge", "c0de_challenge",
                "redirect_ur1"):
        assert extra_params_judged({bad: "x"}) is None, bad
    assert authorize_url_has_reserved_query(
        "https://x.example/auth?st@te=evil") is True
    assert authorize_url_has_reserved_query(
        "https://x.example/auth?st&#97;te=evil") is True
    assert authorize_url_has_reserved_query(
        "https://x.example/auth?prompt=login") is False
    assert extra_params_judged({"prompt": "login"}) is not None


def test_encoded_shadow_keys_refuse():
    known = {"access_token", "scope"}
    for bad in ({"access=5ftoken": "x"},
                {"access&#95;token": "x"},
                {"scope": "a", "sc=6fpe": "b"},
                {"foo": "1", "f=6fo": "2"}):
        assert known_fields_or_none(bad, known) is None, bad
    assert discovery_doc_or_none({"issue=72": "x"}) is None
    assert discovery_doc_or_none({"iss&#117;er": "x"}) is None
    assert known_fields_or_none(
        {"access_token": "x", "custom": "y"}, known) is not None
    assert discovery_doc_or_none(
        {"issuer": "https://idp.example.com"}) is not None


def test_leet_qp_secret_labels_refuse():
    for bad in ("p@ssword hunter2value", "token∶ abcdefghij",
                "=73k-" + FAKE, "s3cret abcdefghij"):
        assert extra_params_judged({"prompt": bad}) is None, bad
        assert error_message_or_default(bad) == "OAuth 流程失败。"
    assert error_message_or_default(
        "password manager is fine") == "password manager is fine"
    assert extra_params_judged({"prompt": "login"}) is not None


def test_variant_endpoint_refuses():
    for bad in ("https://vault。example.com/cb",
                "https://host.example/。。/evil",
                "https://host.example/..;/evil",
                "https://host.example/..⁄evil",
                "https://host.example/%2e%2e%5cevil",
                "https://host.example/cb?x==73k-" + FAKE):
        assert endpoint_text_or_none(bad) is None, bad
    assert endpoint_text_or_none(
        "https://example.com/v1/callback") is not None
    assert endpoint_text_or_none(
        "http://127.0.0.1:8765/callback") is not None


def test_encoded_declaration_and_scope_refuse():
    for bad in (["c&#111;de"], ["S&#50;56"],
                ["code", "c&#111;de"], ["S256", "S=50=35=36"]):
        assert declared_list_or_none(bad) is None, bad
    assert declared_list_or_none(["code"]) == ["code"]
    assert declared_list_or_none(["S256", "plain"]) == ["S256", "plain"]
    payload = token_payload_judged(
        {"access_token": "tok" + "123456789", "scope": "read;write"})
    assert payload is not None and payload["scope"] is None
    payload = token_payload_judged(
        {"access_token": "tok" + "123456789", "scope": "re&#97;d write"})
    assert payload is not None and payload["scope"] is None
    payload = token_payload_judged(
        {"access_token": "tok" + "123456789", "scope": "openid profile"})
    assert payload is not None and payload["scope"] == "openid profile"
    assert opaque_or_none("\u17b4\u17b4", 512) is None
    assert opaque_or_none("statevalue123", 512) == "statevalue123"
