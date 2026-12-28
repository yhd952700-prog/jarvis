"""Label residual shapes (label-check-d 20261228): reserved
placeholders, joiner/private-use shadow spellings, and
separator-split secrets rode the catalog label authority."""
from src.common.catalog_value import label_or_none


def test_reserved_placeholder_label_refused():
    for bad in ("null", "NULL", "ｎｕｌｌ", "none", "undefined",
                "n/a", "global_legacy", "__unassigned__",
                "role:admin", "principal:alice"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("null corp") == "null corp"
    assert label_or_none("none of the above") == "none of the above"
    # label-check-e: team: is a principal-authority namespace,
    # so "team: alpha" is a second identity, not a free label.
    assert label_or_none("team: alpha") is None


def test_joiner_and_invisible_shadow_refused():
    assert label_or_none("alice\u200d") is None
    assert label_or_none("\u200dalice") is None
    assert label_or_none("alice \u200d bob") is None
    # Established internal joiner use keeps (catalog-check e/f).
    assert label_or_none("a\u200db") == "a\u200db"
    assert label_or_none("name\u200cpart") == "name\u200cpart"
    assert label_or_none("alice\u20d0") is None  # enclosing mark
    assert label_or_none("\ue000alice") is None  # private use
    assert label_or_none("alice\u0378") is None  # unassigned
    # Legitimate joiner use keeps: Persian ZWNJ, emoji ZWJ.
    assert label_or_none("می\u200cخواهم") == "می\u200cخواهم"
    assert label_or_none("👨\u200d👩\u200d👧") == "👨\u200d👩\u200d👧"


def test_separator_split_secret_refused():
    a = "A" * 30
    for bad in (f"sk-.{a}", f"sk/-{a}", f"sk:-{a}", f"s.k-{a}",
                f"sk·-{a}", f"ghp/.{a}"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("docs/guide: intro") == "docs/guide: intro"
    assert label_or_none("gpt-4.1") == "gpt-4.1"
    assert label_or_none("my_api_key_v2") == "my_api_key_v2"


def test_legitimate_labels_keep():
    assert label_or_none("café") == "café"
    assert label_or_none("中文标签") == "中文标签"
    assert label_or_none("★") == "★"
    assert label_or_none("*") == "*"
