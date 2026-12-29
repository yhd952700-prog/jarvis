"""oauth-check-k guards: synonym-namespace identities,
dot/slash labelled values, synonym-namespace dict keys,
chinese-bracket/dot/slash declaration vocabulary, wrapped
and labelled endpoint segments, pending custom sensitive
keys.

Probe-proven 2026-12-28 (temp-only, fake values): client_id
accepted account:/person:/worker:/4ccount:alice and
connctr/account:alice beside the bare identity and
magic.link.<value> / my.pin.is.1234 labelled values; extra
params, known-field and discovery dicts accepted
account:author / account密author shadow keys beside author;
declared accepted 【code】 / c.ode / co/de / 【S256】 /
form.post / id.token phantom vocabulary; endpoint accepted
【alice】 host/segment and a bank_account-<digits> segment;
pending custom copy carried bank_account/pin_code keys,
nested sensitive keys and 4uthor/author shadow duplicates.
"""
from src.common.oauth_value import (
    client_id_or_none, declared_list_or_none,
    discovery_doc_or_none, endpoint_text_or_none,
    error_message_or_default, extra_params_judged,
    known_fields_or_none, pending_record_or_none,
    scopes_judged, secret_name_or_none,
    secret_ref_or_none,
)

_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"


def _pending(custom):
    return pending_record_or_none({
        "verifier": _VERIFIER, "created_at": 1000.0,
        "custom": custom}, 2000.0)


def test_synonym_namespace_identities_refuse():
    for bad in ("account:alice", "person:alice",
                "worker:alice", "4ccount:alice",
                "operator:alice", "sender:alice",
                "author:alice", "creator:alice",
                "approver:alice", "reviewer:alice",
                "manager:alice", "leader:alice",
                "staff:alice", "identity:alice",
                "contact:alice", "connctr/account:alice",
                "connctr/person:alice"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert secret_name_or_none(bad) is None, bad
    assert client_id_or_none("oauth:my-idp") == "oauth:my-idp"
    assert client_id_or_none("read:docs") == "read:docs"
    assert client_id_or_none("llama3:8b") == "llama3:8b"
    assert client_id_or_none(
        "urn:example:client") == "urn:example:client"
    assert client_id_or_none(
        "alice@example.com") == "alice@example.com"
    assert client_id_or_none("café-client") == "café-client"


def test_dot_slash_labelled_values_refuse():
    for bad in ("magic.link.abc123456",
                "magic/link/abc123456",
                "credit.sc0re.750", "my.pin.is.1234",
                "pin.code.1234"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert extra_params_judged({"prompt": bad}) is None, bad
        assert error_message_or_default(
            bad) == "OAuth 流程失败。", bad
    assert scopes_judged(["magic.link.abc123456"]) is None
    assert scopes_judged(["read", "account:read"]) == [
        "read", "account:read"]
    assert extra_params_judged(
        {"prompt": "docs/guide"}) is not None
    assert error_message_or_default(
        "version 1.2.3 notes") == "version 1.2.3 notes"
    assert error_message_or_default(
        "pin count is 3") == "pin count is 3"
    assert client_id_or_none("com.example.client") == \
        "com.example.client"


def test_synonym_namespace_keys_refuse():
    for bad in ({"account:author": "x", "author": "y"},
                {"account密author": "x", "author": "y"},
                {"worker:author": "x"}):
        assert extra_params_judged(bad) is None, bad
        assert known_fields_or_none(
            bad, {"access_token", "author"}) is None, bad
        assert discovery_doc_or_none(bad) is None, bad
    assert extra_params_judged({"prompt": "login"}) is not None
    assert discovery_doc_or_none(
        {"issuer": "https://idp.example.com"}) is not None


def test_wrapped_dot_slash_declaration_refuses():
    for bad in (["【code】"], ["c.ode"], ["co/de"],
                ["【S256】"], ["s.256"], ["form.post"],
                ["id.token"], ["code", "【code】"],
                ["code", "c.ode"]):
        assert declared_list_or_none(bad) is None, bad
    assert declared_list_or_none(
        ["code", "id_token", "none"]) == [
            "code", "id_token", "none"]
    assert declared_list_or_none(
        ["S256", "plain", "form_post"]) == [
            "S256", "plain", "form_post"]


def test_wrapped_labelled_endpoint_refuses():
    for bad in ("https://【alice】.example.com/cb",
                "https://host.example/【alice】",
                "https://host.example/bank_account-123456789",
                "https://host.example/pin-code-1234"):
        assert endpoint_text_or_none(bad) is None, bad
    assert endpoint_text_or_none(
        "https://example.com/v1/callback") is not None
    assert endpoint_text_or_none(
        "https://example.com/password-manager") is not None
    assert endpoint_text_or_none(
        "http://[::1]:8765/callback") is not None


def test_pending_custom_sensitive_keys_refuse():
    for bad in ({"bank_account": "123"},
                {"pin_code": "1234"},
                {"nested": {"bank_account": "123"}},
                {"account:author": "x", "author": "y"},
                {"4uthor": "x", "author": "y"}):
        assert _pending(bad) is None, bad
    assert _pending({"author": "alice",
                     "token_count": 5}) is not None
