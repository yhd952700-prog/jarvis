"""pick-check-c guards: invisible identity chars, raw-length first,
cheapest duplicate row, price-source consistency, path/text shapes."""
from src.common.candidate_value import (
    judged_candidate, judged_pool, path_or_none, text_or_empty)


def _cand(mid="a", name="A", price=1, source="registry"):
    return {"model_id": mid, "model_name": name,
            "price_per_1k_tokens": price, "price_source": source}


def test_invisible_identity_rejected():
    for ch in ("\u2028", "\u2029", "\u034f", "\ufe0f", "\U000e0100"):
        assert judged_candidate(_cand(mid=f"gpt{ch}evil")) is None
        assert judged_candidate(_cand(name=f"A{ch}B")) is None
    assert judged_candidate(_cand()) is not None


def test_huge_padding_rejected_before_scan():
    assert judged_candidate(_cand(mid=" " * 5000 + "gpt")) is None
    assert judged_candidate(_cand(name="gpt" + " " * 5000)) is None


def test_duplicate_keeps_cheapest_priced():
    pool = judged_pool([_cand(price=10), _cand(price=1)])
    assert len(pool) == 1 and pool[0]["price_per_1k_tokens"] == 1.0
    pool = judged_pool([_cand(price=None), _cand(price=3)])
    assert pool[0]["price_per_1k_tokens"] == 3.0
    pool = judged_pool([_cand(price=1), _cand(price=10)])
    assert pool[0]["price_per_1k_tokens"] == 1.0


def test_price_source_consistency():
    got = judged_candidate(_cand(price=None, source="registry"))
    assert got["price_source"] == "unknown"
    got = judged_candidate(_cand(price=1, source="registry"))
    assert got["price_source"] == "registry"


def test_path_secret_and_invisible_rejected():
    assert path_or_none("/tmp/sk-1234567890abcdefghij/s.json") is None
    assert path_or_none("/tmp/a\u202eb/s.json") is None
    assert path_or_none("/tmp/a\u2028b/s.json") is None
    assert path_or_none("/tmp/ok/s.json") == "/tmp/ok/s.json"


def test_text_surrogate_sanitised():
    got = text_or_empty("hi\ud800there")
    assert "\ud800" not in got and "hi" in got and "there" in got
    assert text_or_empty("plain") == "plain"
