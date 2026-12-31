"""path-check-c: shadow/invisible/consistency residual shapes."""
import pytest
from src.common.path_value import (alias_component_or_none, component_or_none,
    path_text_or_none, store_filename_or_none)
from src.common.path_quote import quote_path_segments, quote_segment

S = "sk-" + "a" * 24

def test_store_shadow_identity_canonical_or_refused():
    for bad in ("ＣＯＮ.json", "cоn.json", "ｃｏｍ１.db", "CON．json",
                "a\u2800b.json", "a\ufdd0b.json", "a／b.json", "a＼b.json",
                "a.json：ads", "．．/evil.db", "a.json\u00a0", "\u00a0a.json",
                "!!!.json", "_.json", "a\u200d.json", "\u0301a.json",
                "s.k.-" + "a" * 24 + ".json", "a＜b.json"):
        assert store_filename_or_none(bad) is None, bad
    # One canonical identity, not a second shadow file.
    assert store_filename_or_none("ａ.json") == "a.json"
    assert store_filename_or_none("cafe\u0301.json") == "café.json"
    assert store_filename_or_none("a\u00a0b.json") == "a b.json"
    assert store_filename_or_none("a  b.json") == "a b.json"
    assert store_filename_or_none("sub/ｘ.db") == "sub/x.db"
    for good in ("café.json", "报告.json", "★.json", "Москва.json",
                 ".jarvis_x.db", "conman.db", "a.b/c-d_e.json"):
        assert store_filename_or_none(good) == good, good

def test_alias_shadow_refused_legit_kept():
    for bad in ("ＣＯＮ.json", "cоn.json", "a\u2800b", "a\ufdd0b",
                "a／b", "a.json：ads", S[:3] + "|" + S[3:], "!!!.json"):
        assert alias_component_or_none(bad) is None, bad
    assert alias_component_or_none("café.json") == "café.json"
    assert alias_component_or_none("报告（最终）.txt") == "报告（最终）.txt"

def test_quote_shadow_identity():
    for bad in ("a\u2800b", "a\ufdd0b", "аdmin", "a\u200d"):
        with pytest.raises(ValueError):
            quote_segment(bad)
    assert quote_segment("．．") == "%2E%2E"
    assert quote_segment("ａ") == "a"
    assert quote_path_segments("owner/ｒｅｐｏ") == "owner/repo"
    assert quote_segment("café") == "caf%C3%A9"

def test_path_text_invisible_refused():
    for bad in ("/tmp/a\u2800b", "/tmp/a\ufdd0b", "/tmp/a\u200bb",
                "/tmp/a\u202eb"):
        assert path_text_or_none(bad) is None, bad
    assert path_text_or_none("/tmp/café.db") == "/tmp/café.db"
    assert component_or_none("★.json") == "★.json"
