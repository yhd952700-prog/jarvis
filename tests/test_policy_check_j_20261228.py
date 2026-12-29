"""policy-check-j: entity/injection identity, garbage prefix,
encoded secret, filler, shadow keys (2026-12-28)."""
SECRET = "sk-" + "a" * 24


def test_claim_scope_identity_and_prefix():
    from src.common.policy_value import claim_set, scope_set, str_entries
    assert claim_set(["alice&ampbob", "alice&copybob", "alice;bob",
                      "alice|bob", ".admin", "admin..x", "Admin",
                      "AT&T", "café"]) == {"admin", "at&t", "café"}
    assert scope_set(["read;write", "alice&ampbob", "read:write",
                      "svc.*", "*"]) == {"read:write", "svc.*", "*"}
    assert "admin" in claim_set(["x" * 300] * 1000 + ["admin"])
    assert "admin" in claim_set(["user"] * 1000 + ["admin"])
    assert "read" in scope_set([123] * 1000 + ["read"])
    assert "admin" in str_entries([123] * 1000 + ["admin"])


def test_text_encoded_secret_and_filler():
    from src.common.policy_value import (
        exact_text_or_none, single_line_text, text_or_empty)
    for bad in ("%73k-" + "a" * 24, "sk&#45;" + "a" * 24,
                "sk\u2010" + "a" * 24, "\u3164\u2800\ufffc"):
        assert text_or_empty(bad) == ""
        assert exact_text_or_none(bad, 256) is None
        assert single_line_text(bad, 256) == ""
    assert text_or_empty("fish & chips") == "fish & chips"
    assert text_or_empty("100% coverage") == "100% coverage"
    assert exact_text_or_none("café", 256) == "café"


def test_canonical_second_spelling_and_prefix_prefix():
    from src.common.policy_value import (
        canonical_rel_path, path_key, prefix_entries)
    for bad in ("src\u3002security", "src\uff0fsecurity",
                "%73rc/security", "src&#47;security", "src/\u3164",
                "\u00a0src/security\u00a0", "src&sol;security"):
        assert canonical_rel_path(bad) is None, bad
    assert canonical_rel_path(" src/security ") == "src/security"
    assert canonical_rel_path("café/x") == "café/x"
    assert path_key("SRC\uff0fSECURITY") == "src/security"
    assert prefix_entries([""] * 1000 + ["src/security"]) == \
        ("src/security",)
    assert prefix_entries(["docs"] * 1000 + ["src/security"]) == \
        ("docs", "src/security")


def test_bounded_shadow_sensitive_unsafe():
    from src.common.policy_value import bounded_value_ok
    assert bounded_value_ok({"k": [1, "v", True, None]})
    assert bounded_value_ok({"token_count": 3, "country_code": "HK"})
    assert not bounded_value_ok({"Name": "a", "name": "b"})
    assert not bounded_value_ok({"a": 1, "%61": 2})
    assert not bounded_value_ok({"a": 1, "&#97;": 2})
    for key in ("jwt", "database_url", "connection_string",
                "access_key", "auth_code", "verification_code",
                "one_time_code", "apikey2", "password", "api_key"):
        assert not bounded_value_ok({key: "x"}), key
    assert not bounded_value_ok({"a": "%73k-" + "a" * 24})
    assert not bounded_value_ok({"a": "\u3164"})
    assert not bounded_value_ok({"a": 9007199254740993})
    assert bounded_value_ok({"a": 9007199254740991})
