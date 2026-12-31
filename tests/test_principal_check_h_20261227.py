"""Principal-check-h guards: shadow human/reserved spellings,
invisible fillers, separator-split secrets, prefix masking,
unbounded raw scan (20261227)."""
from src.common.principal_names import (
    is_reserved_role_principal,
    normalize_principal,
    principal_or_none,
    principals_or_empty,
)

SECRET = "abcdefghijklmnopqrstuvwx"


def test_shadow_human_prefix_is_same_principal():
    for spelling in (
        "ｈｕｍａｎ：alice",
        "human：alice",
        "humán:alice",
        "humаn:alice",
        "hu man:alice",
        "ｈｕｍａｎ：ｈｕｍａｎ：alice",
    ):
        assert normalize_principal(spelling) == "alice", spelling
        assert principal_or_none(spelling) == "alice", spelling
    # Not the human namespace: a longer word keeps its identity.
    assert principal_or_none("humanity:alice") == "humanity:alice"
    assert principal_or_none("café") == "café"
    assert principal_or_none("alice smith") == "alice smith"


def test_shadow_reserved_spellings_refused():
    for spelling in (
        "ｈｕｍａｎ：role:admin",
        "human：role:admin",
        "humán:role:admin",
        "hu man:role:admin",
        "rоle:admin",
        "principаl:alice",
        "glоbal_legacy",
        "__unаssigned__",
    ):
        assert principal_or_none(spelling) is None, spelling
    assert is_reserved_role_principal("rоle:admin")
    assert is_reserved_role_principal("ｒｏｌｅ：admin")
    assert not is_reserved_role_principal("alice")


def test_invisible_filler_identity_refused():
    for spelling in ("\u2800", "\u3164", "\uffa0", "\u115f",
                     "alice\u2800", "alice\u3164smith",
                     "alice\u17b4", "alice\ufffc"):
        assert principal_or_none(spelling) is None, repr(spelling)
    assert principal_or_none("★") == "★"


def test_separator_split_secret_refused():
    for spelling in (f"sk-/ {SECRET}", f"sk-|{SECRET}",
                     f"sk-: {SECRET}"):
        assert principal_or_none(spelling) is None, spelling


def test_principals_prefix_masking_and_raw_bound():
    assert principals_or_empty(["bob"] * 1000 + ["alice"]) == {
        "alice", "bob"}
    assert principals_or_empty(["!!!"] * 1000 + ["alice"]) == {"alice"}
    # Generator pull stays bounded at the output cap (g batch).
    assert principals_or_empty(
        iter(["bob"] * 1000 + ["alice"])) == {"bob"}
    # Raw length judged before any whole-string scan.
    assert principal_or_none("a" * 5000 + "‮") is None
    assert not is_reserved_role_principal("a" * 5000)
