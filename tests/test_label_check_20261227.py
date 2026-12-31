"""Label residual shapes (label-check 20261227): shadow identity,
filler/pure-punctuation substance, separator-split secret."""
from src.common.catalog_value import capabilities_or_none, label_or_none


def test_fullwidth_is_same_label_not_shadow():
    assert label_or_none("Ａｌｉｃｅ") == "Alice"
    assert capabilities_or_none(["Ａｌｉｃｅ", "Alice"]) == ["Alice"]


def test_homoglyph_and_filler_refused():
    assert label_or_none("\u0430dmin") is None  # Cyrillic a
    assert label_or_none("\u2800") is None
    assert label_or_none("alice\u2800") is None
    assert label_or_none("\u3164") is None
    assert label_or_none("\ufffc") is None


def test_pure_punctuation_no_substance():
    assert label_or_none("!!!") is None
    assert label_or_none("---") is None
    assert label_or_none("★") == "★"
    assert label_or_none("café") == "café"
    assert label_or_none("中文标签") == "中文标签"
    assert label_or_none("*") == "*"


def test_separator_split_secret_refused():
    assert label_or_none("sk-|" + "A" * 30) is None
    assert label_or_none("docs/guide: intro") == "docs/guide: intro"
