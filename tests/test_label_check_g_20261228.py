"""label-check-g: filler/variant-separator/wrapped-reserved residual."""
from src.common.catalog_value import label_or_none as L
from src.common.catalog_value import registry_label_or_none as R


def test_khmer_filler_refused():
    for bad in ("alice\u17b4bob", "alice\u17b5bob", "alice\u17b4",
                "a\u17b4b"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_variant_slash_single_token_refused():
    for bad in ("..\u2044evil", "..\u2215evil", "alice\u2044bob",
                "alice\u2215bob", "alice\u29f8bob", "alice\u29f5bob",
                "alice\u2571bob", "alice\u2216bob", "alice\\bob"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_variant_dot_colon_underscore_refused():
    for bad in ("alice\u16ebbob", "alice\u0701bob", "alice\u2027bob",
                "agent\u02f8alice", "alice\u02cdbob"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_wrapped_reserved_brackets_refused():
    for bad in ("\u00abnull\u00bb", "\u300cnull\u300d",
                "\u300enull\u300f", "\u3008null\u3009",
                "\u300anull\u300b", "\u3010null\u3011",
                "\u00abagent:alice\u00bb"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_legit_labels_keep():
    for good in ("café", "AT&T", "fish & chips", "docs/guide: intro",
                 "[draft] report", "llama3:8b", "gpt-4o", "a/b",
                 "and/or", "Doe, Jane", "100% coverage", "__init__",
                 "--flag--", "read:docs", "null corp", "目录。",
                 "中文标签", "alice.bob", "mary-ann",
                 "user@example.com", "C++", "C#", "node.js",
                 "\u00abbonjour\u00bb", "\u300c\u4e2d\u6587\u300d",
                 "\u3010\u91cd\u8981\u3011\u901a\u77e5",
                 "and \u2044 or"):
        assert L(good) == good, good
    for good in ("jarvis.memory.search", "system.status", "a/b",
                 "vision"):
        assert R(good) == good, good
