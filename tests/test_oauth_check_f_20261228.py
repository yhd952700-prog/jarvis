"""oauth-check-f: windows-alias/traversal identities, unknown
shadow duplicate keys, endpoint backslash confusion."""
from src.common.oauth_value import (
    client_id_or_none, discovery_doc_or_none, endpoint_text_or_none,
    known_fields_or_none, secret_name_or_none, secret_ref_or_none,
)


def test_windows_alias_and_traversal_identities_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                "client.", "../etc/passwd", "a/../b", "a\\b"):
        assert client_id_or_none(bad) is None, bad
        assert secret_ref_or_none(bad) is None, bad
        assert secret_name_or_none(bad) is None, bad
    # legitimate shapes keep passing
    assert client_id_or_none("urn:example:client") == "urn:example:client"
    assert client_id_or_none("my-client_1.example") == "my-client_1.example"
    assert secret_name_or_none("oauth:my-idp") == "oauth:my-idp"
    assert secret_ref_or_none("ref1") == "ref1"


def test_unknown_shadow_duplicate_keys_refused():
    assert known_fields_or_none(
        {"foo": 1, "ｆｏｏ": 2}, {"access_token"}) is None
    assert known_fields_or_none(
        {"foo": 1, "foo\u200b": 2}, {"access_token"}) is None
    assert discovery_doc_or_none(
        {"issuer": "https://example.com", "foo": 1, "ｆｏｏ": 2}) is None
    # single unknown exact field still passes through
    assert known_fields_or_none(
        {"foo": 1}, {"access_token"}) == {"foo": 1}
    assert discovery_doc_or_none(
        {"issuer": "https://example.com", "foo": 1}) is not None


def test_endpoint_backslash_confusion_refused():
    assert endpoint_text_or_none("https:\\\\evil.example\\cb") is None
    assert endpoint_text_or_none("https://example.com\\@evil.example/") is None
    assert endpoint_text_or_none(
        "https://example.com/cb") == "https://example.com/cb"
