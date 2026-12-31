"""oauth-check-j guards: non-ASCII namespace / leet reserved /
tail-variant identities, labelled PII values, bare-email
refusal, sensitive/shadow dict keys, wrapped/leet declaration
vocabulary, wrapped endpoint host/segment.

Probe-proven 2026-12-28 (temp-only, fake values): client_id
accepted human<sep>alice / nu11 / gl0bal_legacy / alice• /
labelled ID/magic-link values / passw0rd beside the bare
identities and refused bare alice@example.com; extra params
accepted labelled values, voter_id/magic_link keys and
4uthor/author shadow duplicates; known/discovery accepted
access_t0ken / 1ssuer leet shadow keys, PII keys and foo/f00
duplicates; declared accepted [code]/c0de/code• beside code;
endpoint accepted [alice].example.com host, [alice] segment
and labelled segments; error message rode labelled PII.
"""
from src.common.oauth_value import (
    client_id_or_none, declared_list_or_none,
    discovery_doc_or_none, endpoint_text_or_none,
    error_message_or_default, extra_params_judged,
    known_fields_or_none, secret_name_or_none,
    secret_ref_or_none,
)


def test_namespace_leet_tail_identities_refuse():
    for bad in ("human密alice", "role\U0001f600alice",
                "agent€carol", "nu11", "n0ne", "undef1ned",
                "gl0bal_legacy", "alice•", "alice。"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert secret_name_or_none(bad) is None, bad
    assert client_id_or_none("alice密bob") == "alice密bob"
    assert client_id_or_none("café-client") == "café-client"
    assert secret_name_or_none("oauth:my-idp") == "oauth:my-idp"


def test_labelled_values_refuse_bare_email_keeps():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc123456", "invite_code-abc123",
                "credit-score-750", "取件码-123456",
                "passw0rd", "s3cret", "t0ken"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert extra_params_judged({"prompt": bad}) is None, bad
    assert client_id_or_none(
        "alice@example.com") == "alice@example.com"
    assert secret_ref_or_none(
        "alice@example.com") == "alice@example.com"
    assert client_id_or_none("token_count") == "token_count"
    assert client_id_or_none("author") == "author"
    assert client_id_or_none(
        "password-manager") == "password-manager"
    assert extra_params_judged(
        {"prompt": "信用分 750"}) is None
    assert error_message_or_default(
        "信用分 750") == "OAuth 流程失败。"
    assert error_message_or_default(
        "password manager is fine") == "password manager is fine"


def test_sensitive_shadow_keys_refuse():
    for bad in ({"voter_id": "x"}, {"credit_score": "750"},
                {"身份证号": "1101"},
                {"magic_link": "abc123456"},
                {"passw0rd": "x"},
                {"4uthor": "x", "author": "y"}):
        assert extra_params_judged(bad) is None, bad
    assert extra_params_judged({"prompt": "login"}) is not None
    assert extra_params_judged(
        {"login_hint": "alice@example.com"}) is not None


def test_known_discovery_shadow_keys_refuse():
    known = {"access_token", "scope", "author"}
    for bad in ({"access_t0ken": "x"}, {"voter_id": "x"},
                {"身份证号": "1101"}, {"magic_link": "abc"},
                {"foo": "1", "f00": "2"},
                {"4uthor": "x", "author": "y"}):
        assert known_fields_or_none(bad, known) is None, bad
    assert known_fields_or_none(
        {"access_token": "x", "custom": "y"}, known) is not None
    for bad in ({"1ssuer": "x"}, {"issu3r": "x"},
                {"voter_id": "x"}):
        assert discovery_doc_or_none(bad) is None, bad
    assert discovery_doc_or_none(
        {"issuer": "https://idp.example.com",
         "jwks_uri": "https://idp.example.com/jwks"}) is not None


def test_wrapped_leet_declaration_refuses():
    for bad in (["[code]"], ["c0de"], ["code•"], ["[S256]"],
                ["code", "c0de"]):
        assert declared_list_or_none(bad) is None, bad
    assert declared_list_or_none(
        ["code", "id_token", "none"]) == ["code", "id_token",
                                           "none"]
    assert declared_list_or_none(["S256", "plain"]) == [
        "S256", "plain"]


def test_wrapped_labelled_endpoint_refuses():
    for bad in ("https://[alice].example.com/cb",
                "https://host.example/[alice]",
                "https://host.example/身份证号-110101199001011234",
                "https://host.example/magic_link-abc123456",
                "https://host.example/cb?prompt=身份证号-1101"):
        assert endpoint_text_or_none(bad) is None, bad
    assert endpoint_text_or_none(
        "https://example.com/v1/callback") is not None
    assert endpoint_text_or_none(
        "http://127.0.0.1:8765/callback") is not None
    assert endpoint_text_or_none(
        "http://[::1]:8765/callback") is not None
