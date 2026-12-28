"""identity-check-f: reserved/secret/enclosing/huge-int/issuer residual."""
from src.common.identity_value import (
    account_row_text_or_default, display_name_or_none,
    fingerprint_or_none, identity_epoch_or_none,
    identity_text_or_empty, identity_timeout_or_default,
    issuer_or_none, metadata_or_none, permission_or_none,
    plain_identity_mapping, principals_or_empty,
)

SECRET = "sk-live-1234" + "567890abcdef"


def test_reserved_secret_enclosing_identity():
    for bad in ("null", "NONE", "undefined", "n/a", "global_legacy",
                "role:admin", "principal:alice", "__unassigned__",
                "alice\u20d0", SECRET):
        assert identity_text_or_empty(bad) == "", bad
        assert display_name_or_none(bad) is None, bad
    assert principals_or_empty(["null", "alice", "role:admin"]) == ["alice"]
    assert account_row_text_or_default("null", "DEF") == "DEF"
    assert identity_text_or_empty("café") == "café"
    assert identity_text_or_empty("null corp") == "null corp"
    assert display_name_or_none("贾维斯") == "贾维斯"
    assert permission_or_none("null") is None
    assert permission_or_none("read:all\u20d0") is None
    assert permission_or_none(SECRET) is None
    assert permission_or_none("role:admin") == "role:admin"
    assert permission_or_none("read:all") == "read:all"


def test_metadata_reserved_secret_bidi():
    assert metadata_or_none({"null": 1}) is None
    assert metadata_or_none({"alice\u20d0": 1}) is None
    assert metadata_or_none({SECRET: 1}) is None
    assert metadata_or_none({"k": SECRET}) is None
    assert metadata_or_none({"k": {"nested": [SECRET]}}) is None
    assert metadata_or_none({"k": "a\u202eb"}) is None
    assert metadata_or_none({"team": "café", "n": 1}) == \
        {"team": "café", "n": 1}


def test_epoch_timeout_huge_int_no_crash():
    assert identity_epoch_or_none(10 ** 400) is None
    assert identity_timeout_or_default(10 ** 400, 5.0, 1.0, 10.0) == 5.0
    assert identity_epoch_or_none(1700000000) == 1700000000.0


def test_issuer_numeric_ip_and_one_identity():
    # Hex/decimal inet_aton spellings of 127.0.0.1 rode as public.
    assert issuer_or_none("https://0x7f000001") is None
    assert issuer_or_none("https://2130706433") is None
    assert issuer_or_none("https://0177.0.0.1") is None
    assert issuer_or_none("https://%65xample.com") is None
    assert issuer_or_none("https://example..com") is None
    assert issuer_or_none("https://-example.com") is None
    # One identity: case/trailing-dot/default-port spellings fold.
    assert issuer_or_none("https://EXAMPLE.com./oidc") == \
        "https://example.com/oidc"
    assert issuer_or_none("https://example.com:443/oidc") == \
        "https://example.com/oidc"
    assert issuer_or_none("https://example.com:8443/oidc") == \
        "https://example.com:8443/oidc"
    assert issuer_or_none("https://8.8.8.8/oidc") == "https://8.8.8.8/oidc"


def test_fingerprint_and_plain_mapping_shadow():
    assert fingerprint_or_none("PRIVATE\u200dKEY " + "a" * 40) is None
    assert fingerprint_or_none(SECRET + "a" * 20) is None
    assert fingerprint_or_none("a" * 39 + "\u20d0") is None
    assert fingerprint_or_none("ab" * 20) == "ab" * 20
    assert plain_identity_mapping({"alice": 1, "ａlice": 2}) is None
    assert plain_identity_mapping({"k" * 10000: 1}) is None
    assert plain_identity_mapping({"alice": 1}) == {"alice": 1}
