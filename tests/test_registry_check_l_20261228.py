"""registry-check-l: variant/overlay/namespace identity, bare
email keep, disclosed variant/PII members, numeric host
canonical form, params synonym/shadow keys, space variants."""
from src.common import registry_value as rv


def test_variant_overlay_namespace_identity_refused():
    for bad in ("alice\u2022bob", "alice\u2044bob",
                "alice\u29f5bob", "alice\u2982bob",
                "a\u0336lice", "subject:alice", "login:alice",
                "agent:alice", "chief:alice",
                "human\u2022alice", "gl0bal_legacy"):
        assert rv.registry_name_or_none(bad) is None, bad
        assert rv.error_code_or_none(bad) is None, bad
    for good in ("alice.bob", "mary-ann", "caf\u00e9",
                 "llama3:8b", "read:docs", "a/b",
                 "system.status", "session.open", "E_AUTH"):
        assert rv.registry_name_or_none(good) == good, good


def test_bare_email_kept_labelled_refused():
    assert rv.registry_name_or_none(
        "alice@example.com") == "alice@example.com"
    assert rv.registry_text_or_none(
        "alice@example.com") == "alice@example.com"
    assert rv.egress_text_or_none(
        "alice@example.com") == "alice@example.com"
    assert rv.registry_text_or_none(
        "email: alice@example.com") is None
    assert rv.registry_text_or_none(
        "password manager notes") == "password manager notes"
    # Real egress entries describe fields without values;
    # mentioning the header/token kind is not a secret, a
    # value after it still refuses.
    prose = ("fields; Authorization: Bearer")
    assert rv.egress_text_or_none(prose) == prose
    prose2 = "access/refresh token only stored locally"
    assert rv.egress_text_or_none(prose2) == prose2
    assert rv.egress_text_or_none(
        "Authorization: Bearer abcdefghijklmnop") is None


def test_disclosed_variant_wrapped_overlay_pii_refused():
    for bad in (["docs/alice\u2022bob.txt"],
                ["docs/[alice].txt"],
                ["docs/\u00abalice\u00bb.txt"],
                ["docs/a\u0336lice.txt"],
                ["[docs]/a.md"],
                ["docs/\u8eab\u4efd\u8bc1\u53f7"
                 "-110101199001011234.txt"],
                ["docs/magic_link-abcdefghijklmnop.txt"]):
        assert rv.egress_disclosed_in_or_none(bad) is None, bad
    assert rv.egress_disclosed_in_or_none(
        ["docs/notes.txt", "docs/password-manager.txt"]) == (
            "docs/notes.txt", "docs/password-manager.txt")


def test_host_numeric_canonical_and_bracket_refused():
    for spelling in ("0x7f000001", "2130706433",
                     "0177.0.0.1", "127.1", "0x7f.0.0.1"):
        assert rv.egress_host_or_none(spelling) == "127.0.0.1", \
            spelling
        assert rv.egress_is_loopback(spelling) is True
    for bad in ("[example.com]", "[127.0.0.1]",
                "[example.com]:8080"):
        assert rv.egress_host_or_none(bad) is None, bad
    assert rv.egress_host_or_none("[::1]:8080") == "::1"
    assert rv.egress_host_or_none("example.com:8080") == \
        "example.com"


def test_params_synonym_leet_and_shadow_keys_dropped():
    judged = rv.judged_registry_params({
        "magic_link": "x", "invite_code": "y",
        "passw0rd": "z", "author": "a", "[author]": "b",
        "4uthor": "c", "token_count": 3,
        "nested": {"session_token": "s", "name": "n"},
        "rows": [{"reset_code": "r", "id": 1}],
    })
    assert judged == {
        "author": "a", "token_count": 3,
        "nested": {"name": "n"}, "rows": [{"id": 1}]}


def test_space_variant_refused_sentinel_kept():
    for bad in ("[alice]", "alice\u2022bob", "a\u0336lice",
                "subject:alice", "gl0bal_legacy",
                "[global_legacy]"):
        assert rv.judged_registry_space(bad) is None, bad
    assert rv.judged_registry_space("alice") == "alice"
    assert rv.judged_registry_space(
        "global_legacy") == "global_legacy"
    assert rv.judged_registry_space(
        "alice@example.com") == "alice@example.com"
