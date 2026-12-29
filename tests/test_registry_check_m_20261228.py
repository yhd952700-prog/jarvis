"""registry-check-m: space-token second identity, pipe variant
separator, disclosed wrapped/leet-reserved members, host
double trailing dot, params space-token values."""
from src.common import registry_value as rv


def test_space_token_second_identity_refused():
    for bad in ("teacher account:alice",
                "lead human\u5bc6alice", "team nu11"):
        assert rv.registry_name_or_none(bad) is None, bad
        assert rv.registry_text_or_none(bad) is None, bad
        assert rv.egress_text_or_none(bad) is None, bad
    for good in ("Alice Smith", "read:docs guide",
                 "modern \u2022 calm", "token count 5",
                 "bank account explained"):
        assert rv.registry_name_or_none(good) == good, good
        assert rv.registry_text_or_none(good) == good, good


def test_pipe_variant_separator_refused():
    for bad in ("alice|bob", "alice\uff5cbob",
                "alice\u2502bob", "alice\u2016bob",
                "alice\u00a6bob", "alice<bob>"):
        assert rv.registry_name_or_none(bad) is None, bad
        assert rv.judged_registry_space(bad) is None, bad
    assert rv.registry_name_or_none("a | b") == "a | b"
    assert rv.registry_name_or_none("alice.bob") == "alice.bob"


def test_disclosed_wrapped_leet_pipe_refused():
    for bad in (["docs/\u3010alice\u3011.txt"],
                ["docs/\u3010docs\u3011/a.md"],
                ["docs/nu11.txt"],
                ["docs/alice|bob.txt"]):
        assert rv.egress_disclosed_in_or_none(bad) is None, bad
    assert rv.egress_disclosed_in_or_none(
        ["docs/notes.txt", "docs/password-manager.txt"]) == (
            "docs/notes.txt", "docs/password-manager.txt")


def test_host_double_trailing_dot_refused():
    for bad in ("example.com..", "example.com...",
                "example.com..:8080", "1.2.3.4.."):
        assert rv.egress_host_or_none(bad) is None, bad
    assert rv.egress_host_or_none("example.com.") == \
        "example.com"
    assert rv.egress_host_or_none("example.com.:8080") == \
        "example.com"
    assert rv.egress_host_or_none("127.0.0.1.") == "127.0.0.1"


def test_params_space_token_values_dropped():
    judged = rv.judged_registry_params({
        "note": "team nu11", "author": "a",
        "nested": {"x": "teacher account:alice", "name": "n"},
        "rows": [{"note": "lead human\u5bc6alice", "id": 1}],
        "token_count": 3,
    })
    assert judged == {
        "author": "a", "nested": {"name": "n"},
        "rows": [{"id": 1}], "token_count": 3}
