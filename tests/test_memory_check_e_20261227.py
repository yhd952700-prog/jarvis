"""memory-check-e guards: invisible identity, sensitive-key variants,
unbounded set scan, future timestamps, embedding/score shapes."""
import time

from src.common import memory_value as m


def test_invisible_mn_identity_and_legit_joiners():
    assert m.judged_identity("alice\u034f") is None
    assert m.judged_identity("alice\ufe0f") is None
    assert m.judged_id("alice\U000e0100") is None
    assert m.judged_text_or_none("word\u034fjoin") is None
    # ZWNJ/ZWJ are legitimate in names and emoji sequences.
    assert m.judged_text_or_none("می\u200cخواهم") is not None
    assert m.judged_text_or_none("👨\u200d👩\u200d👧") is not None
    assert m.judged_text_or_none("❤️") is not None


def test_str_list_bounded_deduped():
    assert m.judged_str_list(["a", "a", "b", " b "]) == ["a", "b"]
    big = {f"k{i:07d}" for i in range(50000)}
    out = m.judged_str_list(big, cap=10)
    assert len(out) == 10
    items = m.judged_str_list(["x" * 50000] * 5)
    assert all(len(x) <= 10000 for x in items) or items == []


def test_context_sensitive_variants_and_dup_keys():
    out = m.clean_context({
        "x-api-key": "v", "auth": "v", "bearer": "v", "cookie": "v",
        "session": "v", "otp": "123456", "nested": {"x_api_key": "v"},
        "author": "alice", "tokenizer": "bpe",
        "a ": "1", "a": "2", "alice\u034f": 1,
    })
    for key in ("x-api-key", "auth", "bearer", "cookie", "session", "otp"):
        assert key not in out
    assert out["nested"] == {}
    assert out["author"] == "alice"
    assert out["a"] == "1"
    assert "alice\u034f" not in out


def test_score_ascii_and_embedding_and_future():
    assert m.judged_score("١") == 0.5
    assert m.judged_score("1_0") == 0.5
    assert m.judged_score("0.25") == 0.25
    assert m.judged_embedding([]) is None
    assert m.judged_embedding([1e308]) is None
    assert m.judged_embedding([0.1, -0.2]) == [0.1, -0.2]
    assert m.judged_timestamp(253402300799.0) == 0.0
    now = time.time()
    assert m.judged_timestamp(now) == now
