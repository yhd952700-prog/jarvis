"""principal-check-j: placeholder/homoglyph/compat shadow principals."""
from src.common.principal_names import (
    normalize_principal, principal_or_none, principals_or_empty)


def test_reserved_placeholders_refused():
    for name in ("null", "none", "undefined", "n/a", "NULL",
                 "ｎｕｌｌ", "ｎｏｎｅ", "null ", " human:null"):
        assert principal_or_none(name) is None, name
    assert principal_or_none("null corp") == "null corp"
    assert principal_or_none("alice") == "alice"


def test_mixed_homoglyph_shadow_refused_pure_script_kept():
    assert principal_or_none("аlice") is None
    assert principal_or_none("αlice") is None
    assert principal_or_none("alice") == "alice"
    assert principal_or_none("анна") == "анна"
    assert principal_or_none("café 团队") == "café 团队"


def test_compat_spellings_one_identity():
    assert principal_or_none("ａｌｉｃｅ") == "alice"
    assert normalize_principal("ａｌｉｃｅ") == "alice"
    assert normalize_principal("𝐚𝐥𝐢𝐜𝐞") == "alice"
    assert principals_or_empty(
        ["alice", "ａｌｉｃｅ", "аlice", "null"]) == frozenset({"alice"})


def test_enclosing_mark_shadow_refused():
    assert principal_or_none("alice⃐") is None
    assert principal_or_none("alice⃣") is None
    assert principal_or_none("alice") == "alice"
