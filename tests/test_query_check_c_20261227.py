"""Query-check-c guards: pagination verdict refill, query_text
shapes, capped terms container shapes. Probe-proven defects:
tampered verdicts rode through unbounded/negative (slice wrap),
evil __int__/str-subclass hooks ran, garbage needle crashed or
matched everything, dict keys became terms, infinite term
iterables hung."""
import pytest

from src.common import pagination as P
from src.common.query_text import (
    contains_folded, find_folded, fold_query, like_escape)
from src.common.query_value import capped_query_terms

SECRET = "sk-live-QUERYCHECKCSECRET"


def _stub(monkeypatch, verdict):
    monkeypatch.setattr(P, "_judge", lambda m, p: verdict)


def test_verdict_refill_bounded(monkeypatch):
    _stub(monkeypatch, {"limit": "999999999"})
    assert P.clamp_limit(10) == 1  # fail-closed, never unbounded
    _stub(monkeypatch, {"offset": "-5"})
    assert P.clamp_offset(0) == 0
    _stub(monkeypatch, {"limit": "10", "offset": "999999999"})
    assert P.clamp_page(10, 0) == (1, 0)
    _stub(monkeypatch, {"limit": "9" * 100000})
    assert P.clamp_limit(10) == 1
    _stub(monkeypatch, {"page_start": "-2", "page_len": "999",
                        "has_more": True, "next_offset": "-1",
                        "total": "-3", "limit": "99999",
                        "offset": "-7", "truncated": False})
    with pytest.raises(RuntimeError):
        P.paginate([1, 2, 3, 4, 5], limit=2, offset=0)
    # inconsistent has_more/next_offset also refused
    _stub(monkeypatch, {"page_start": "0", "page_len": "2",
                        "has_more": False, "next_offset": "2",
                        "total": "5", "limit": "2",
                        "offset": "0", "truncated": False})
    with pytest.raises(RuntimeError):
        P.paginate([1, 2, 3, 4, 5], limit=2, offset=0)
    # honest verdict still pages
    _stub(monkeypatch, {"page_start": "0", "page_len": "2",
                        "has_more": True, "next_offset": "2",
                        "total": "5", "limit": "2",
                        "offset": "0", "truncated": True})
    r = P.paginate([1, 2, 3, 4, 5], limit=2, offset=0)
    assert r["items"] == [1, 2] and r["next_offset"] == 2


def test_fact_exact_shapes(monkeypatch):
    seen = {}

    def judge(method, params):
        seen.update(params)
        return {"limit": "1"}

    monkeypatch.setattr(P, "_judge", judge)

    class Evil:
        def __int__(self):
            raise AssertionError("evil __int__ ran")

    class EvilInt(int):
        def __int__(self):
            raise AssertionError("evil int subclass ran")

    P.clamp_limit(Evil())
    assert seen["limit"] == {"kind": "invalid", "value": None}
    P.clamp_limit(EvilInt(5))
    assert seen["limit"]["kind"] == "invalid"
    P.clamp_limit({"api_key": SECRET})
    assert SECRET not in str(seen)
    # huge ints stay bounded facts, clamp semantics preserved
    P.clamp_limit(10 ** 200000)
    assert len(seen["limit"]["value"]) <= 19
    # spec coercions preserved
    P.clamp_limit(" 10 ")
    assert seen["limit"] == {"kind": "value", "value": "10"}
    P.clamp_limit(3.7)
    assert seen["limit"] == {"kind": "value", "value": "3"}


def test_paginate_items_exact_sequence(monkeypatch):
    _stub(monkeypatch, {"page_start": "0", "page_len": "1",
                        "has_more": False, "next_offset": None,
                        "total": "1", "limit": "2",
                        "offset": "0", "truncated": False})
    for bad in ({"a": 1}, {1, 2}, iter([1, 2]), "ab", None, 5):
        with pytest.raises(TypeError):
            P.paginate(bad)
    assert P.paginate((1,))["items"] == [1]


def test_query_text_shapes():
    class EvilStr(str):
        def strip(self):
            raise AssertionError("evil strip ran")

    assert fold_query(EvilStr("ABC")) == ""
    assert fold_query(" ABC ") == "abc"
    assert contains_folded("abc", ["a"]) is False
    assert contains_folded("abc", None) is False
    assert contains_folded("abc", "") is True
    assert contains_folded("ABC", "b") is True
    assert find_folded("abc", ["a"]) is None
    assert find_folded("abc", None) is None
    assert find_folded("abc", "b") == (1, 2)
    with pytest.raises(TypeError):
        like_escape(EvilStr("a%b"))
    with pytest.raises(ValueError):
        like_escape("x" * 100001)
    assert like_escape("a%b_c") == "a\\%b\\_c"


def test_capped_terms_shapes():
    assert capped_query_terms({"alpha": 1}) == []
    assert capped_query_terms(iter(["alpha"])) == []

    class EvilStr(str):
        def strip(self):
            raise AssertionError("evil strip ran")

    assert capped_query_terms([EvilStr("hello"), " world "]) == ["world"]
    assert capped_query_terms(["a", "a", "b"], cap=True) == ["a", "b"]
    # scan is bounded even for a huge materialised list
    assert capped_query_terms([123] * 200000 + ["late"]) == []
