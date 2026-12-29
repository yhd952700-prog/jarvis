"""policy-check-k: synonym secret, variant/QP/homoglyph identity,
garbage prefix, shadow bounded keys, variant path separators
(2026-12-28)."""


def test_synonym_secret_never_rides_text():
    from src.common.policy_value import (
        bounded_value_ok, exact_text_or_none, single_line_text,
        text_or_empty)
    for bad in ("magic_link " + "abcdefghij" + "123456",
                "invite_code " + "abcdefghij",
                "reset_code " + "abcdef",
                "verification_code " + "123456",
                "session_token " + "abcdefghij"):
        assert text_or_empty(bad) == ""
        assert single_line_text(bad, 256) == ""
        assert exact_text_or_none(bad, 256) is None
        assert not bounded_value_ok({"note": bad})
    assert text_or_empty("password manager") == "password manager"
    assert text_or_empty("token count is 3") == "token count is 3"
    assert bounded_value_ok({"note": "password manager"})


def test_claim_scope_variant_identity_and_prefix():
    from src.common.policy_value import (
        claim_set, prefix_entries, scope_set, str_entries)
    bad = ["alice\u2022bob", "agent\u2236alice", "alice\u2044bob",
           "alice\u29f5bob", "\u00abalice\u00bb", "alice\u3002",
           "alice=20bob", "=61lice", "\u0251lice", "\u0430lice",
           "\u1d00lice", "alice\u00b7bob", "a\u0336lice"]
    assert claim_set(bad + ["Admin", "AT&T", "café",
                            "\uff21\uff24\uff2d\uff29\uff2e"]) == {
        "admin", "at&t", "café"}
    assert scope_set(bad + ["read:write", "svc.*", "*",
                            "\uff32\uff25\uff21\uff24"]) == {
        "read:write", "svc.*", "*", "READ"}
    assert "admin" in claim_set([None] * 10001 + ["admin"])
    assert "read" in scope_set([None] * 10001 + ["read"])
    assert "x" in str_entries([None] * 10001 + ["x"])
    assert "src/security" in prefix_entries(
        [None] * 10001 + ["src/security"])


def test_bounded_shadow_and_leet_keys():
    from src.common.policy_value import bounded_value_ok
    assert not bounded_value_ok(
        {"enabled": True, "enabled\u3002": False})
    assert not bounded_value_ok({"enabled": True, "[enabled]": False})
    assert not bounded_value_ok({"enabled": True, "enabl=65d": False})
    assert not bounded_value_ok({"a": 1, "=61": 2})
    assert not bounded_value_ok({"p@ssword": "x"})
    assert bounded_value_ok({"token_count": 3, "country_code": "HK"})
    assert bounded_value_ok({"enabled": True, "note": "ok"})


def test_canonical_variant_separators():
    from src.common.policy_value import canonical_rel_path, path_key
    for bad in ("src\u29f8security", "src\u29f5security",
                "src\u2572security", "src\u2024security",
                "C\u2236windows", "src\u2236ads", "src=2fsecurity",
                "src\u30fbsecurity", "src\u2022security"):
        assert canonical_rel_path(bad) is None, bad
    assert canonical_rel_path("src/security") == "src/security"
    assert canonical_rel_path("docs/guide.md") == "docs/guide.md"
    assert path_key("src\u29f8security") == "src/security"
    assert path_key("SRC\u2024SECURITY") == "src.security"
