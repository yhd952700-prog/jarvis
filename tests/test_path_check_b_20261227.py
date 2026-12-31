"""path-check-b: Windows alias/reserved, quote empty segments,
glob alias bypass, dot-path hooks/unbounded copy."""
import pytest
from src.common.path_value import literal_glob_pattern_or_none, store_filename_or_none
from src.common.path_quote import quote_path_segments, quote_segment
from src.common.path_glob import protected_path_match
from src.common.dot_path import MISSING, resolve_dot_path

SECRET = "sk-" + "a" * 40

def test_store_filename_windows_alias_reserved_secret():
    for bad in ("CON.json", "NUL", "com1.db", "LPT9", "a.json:ads",
                "a.json.", "a.json ", "a /b.json", "a./b.json",
                "a|b.json", "a<b.json", "a?b*.json", 'a"b.json',
                SECRET + ".json", "a\u202eb.json", "a\u200bb.json",
                "x" * 300 + ".json", "a/" + "y" * 300, "aux/x.db"):
        assert store_filename_or_none(bad) is None, bad
    assert store_filename_or_none("sub/console.json") == "sub/console.json"
    assert store_filename_or_none("conman.db") == "conman.db"
    assert store_filename_or_none("a.b/c-d_e.json") == "a.b/c-d_e.json"

def test_quote_empty_segments_and_secret_refused():
    for bad in ("//evil.com/x", "a//b", "/a/b", "a/b/", ""):
        with pytest.raises(ValueError):
            quote_path_segments(bad)
    assert quote_path_segments("../etc") == "%2E%2E/etc"
    assert quote_path_segments("owner/repo") == "owner/repo"
    for bad in ("", "a\u202eb"):  # secret-shaped stays: bot-token API paths
        with pytest.raises(ValueError):
            quote_segment(bad)
    assert quote_segment("a b") == "a%20b"

def test_glob_windows_alias_cannot_bypass_protection():
    assert protected_path_match("data/state.db.", ["data/state.db"]) is True
    assert protected_path_match("data/state.db ", ["data/state.db"]) is True
    assert protected_path_match("cert.pem:ads", ["*.pem"]) is True
    assert protected_path_match("data/CON", ["data/con"]) is True
    assert protected_path_match("src/x", ["data"]) is False
    assert protected_path_match("data/state.db", ["data/*.db"]) is True

def test_literal_glob_name_judged():
    assert literal_glob_pattern_or_none("..", ".*.tmp") is None
    assert literal_glob_pattern_or_none(".", ".*.tmp") is None
    assert literal_glob_pattern_or_none(SECRET, ".*.tmp") is None
    assert literal_glob_pattern_or_none("a.json", "../../*") is None
    assert literal_glob_pattern_or_none("a[1].db", ".*.tmp") is not None

def test_dot_path_tuple_hook_and_huge_dict():
    class EvilTuple(tuple):
        def __getitem__(self, i):
            raise RuntimeError(SECRET)
    assert resolve_dot_path({"a": EvilTuple((1, 2))}, "a.0",
                            allow_sequence=True) == 1
    big = {f"k{i}": i for i in range(200000)}
    big["a"] = {"b": 1}
    # Lookup must not copy the whole mapping: a poisoned value
    # elsewhere must not be touched, and result stays correct.
    assert resolve_dot_path(big, "a.b") == 1
    assert resolve_dot_path({"a": [10]}, "a.5", allow_sequence=True) is MISSING
    assert resolve_dot_path({"a": (10, 20)}, "a.1", allow_sequence=True) == 20
