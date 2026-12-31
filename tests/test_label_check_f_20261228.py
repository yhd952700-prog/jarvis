"""Label residual shapes (label-check-f 20261228): punctuation-
split secrets, traversal/empty path segments, entity/escape
encoded shadows, Windows $ devices / ADS extensions, and
punctuation-wrapped reserved identities rode the catalog
label authority beside the bare label."""
from src.common.catalog_value import label_or_none


def test_punctuation_split_secret_refused():
    a = "A" * 30
    for bad in (f"s,k-{a}", f"s;k-{a}", f"s(k-{a}", f"s[k-{a}",
                f"s<k-{a}", f"s'k-{a}", f's"k-{a}', f"s`k-{a}",
                f"s*k-{a}", f"s&k-{a}", f"s?k-{a}", f"s!k-{a}",
                f"s$k-{a}", f"s^k-{a}", f"ghp,{a}", f"ghp;{a}",
                f"sk,{a}", f"sk;{a}", f"sk({a}"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("hello, world") == "hello, world"
    assert label_or_none("one; two") == "one; two"


def test_traversal_and_empty_segments_refused():
    for bad in ("../alice", "..\\alice", "./alice",
                "alice/../bob", "alice//bob", "/alice",
                "alice/", "c:/alice", "c:\\alice",
                "\\\\server\\share", "//server/share"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("a/b") == "a/b"
    assert label_or_none("and/or") == "and/or"
    assert label_or_none("docs/guide: intro") == \
        "docs/guide: intro"
    assert label_or_none("llama3:8b") == "llama3:8b"


def test_entity_escape_encoded_shadow_refused():
    for bad in ("&#97;lice", "&#x61;lice", "alice&amp;bob",
                "\\u0061lice", "\\x61lice"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("rock & roll") == "rock & roll"
    assert label_or_none("100% coverage") == "100% coverage"


def test_windows_dollar_device_and_ads_ext_refused():
    for bad in ("conin$", "conout$", "clock$", "conin$.txt",
                "clock$.log", "alice:ads.txt",
                "alice:ads.bak"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("console") == "console"
    assert label_or_none("read:docs") == "read:docs"


def test_punctuation_wrapped_reserved_refused():
    for bad in ("(null)", "[null]", "null,", "*null*",
                "-null-", "'null'", '"null"', "null!",
                "(none)", "[agent:alice]", "(con)",
                "[aux]", "'nul'"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("[draft] report") == "[draft] report"
    assert label_or_none("(usd) price") == "(usd) price"
    assert label_or_none("(null) corp") == "(null) corp"
    assert label_or_none("__init__") == "__init__"
    assert label_or_none("--flag--") == "--flag--"
    assert label_or_none("café") == "café"
    # Free-text face keeps ordinary words.
    assert label_or_none("(null)", allow_reserved=True) == \
        "(null)"
