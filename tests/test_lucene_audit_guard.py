from src.common.search_value import (
    analyzer_pair_may_search,
    judged_analyzer_pair,
)

BASE = dict(index_analyzer="smartcn", query_analyzer="smartcn",
            declared_asymmetry=None, space_filter_pinned=True)


def test_matched_analyzer_pair_may_search():
    assert judged_analyzer_pair(**BASE) == "matched"
    assert analyzer_pair_may_search(**BASE) is True
    std = dict(BASE, index_analyzer="standard",
               query_analyzer="standard")
    assert judged_analyzer_pair(**std) == "matched"


def test_mismatched_analyzer_never_searches_silently():
    # indexed with one tokenizer, queried with another: terms
    # never line up and Chinese text silently returns nothing
    bad = dict(BASE, query_analyzer="standard")
    assert judged_analyzer_pair(**bad) == "refuse_analyzer_mismatch"
    assert analyzer_pair_may_search(**bad) is False
    # keyword-indexed exact ids queried as analyzed text also miss
    kw = dict(BASE, index_analyzer="keyword",
              query_analyzer="standard")
    assert judged_analyzer_pair(**kw) == "refuse_analyzer_mismatch"


def test_declared_asymmetry_only_for_known_pairs():
    edge = dict(BASE, index_analyzer="edge_ngram",
                query_analyzer="standard",
                declared_asymmetry="edge_ngram->standard")
    assert judged_analyzer_pair(**edge) == "declared_asymmetry"
    assert analyzer_pair_may_search(**edge) is True
    syn = dict(BASE, index_analyzer="standard",
               query_analyzer="synonym",
               declared_asymmetry="standard->synonym")
    assert judged_analyzer_pair(**syn) == "declared_asymmetry"
    # a declaration naming a different pair does not bless this one
    wrong = dict(edge, declared_asymmetry="standard->synonym")
    assert judged_analyzer_pair(**wrong) == "refuse_analyzer_mismatch"
    # unknown asymmetry stays refused even when declared verbatim
    unknown = dict(BASE, index_analyzer="smartcn",
                   query_analyzer="english",
                   declared_asymmetry="smartcn->english")
    assert judged_analyzer_pair(
        **unknown) == "refuse_analyzer_mismatch"


def test_unpinned_space_and_garbage_never_search():
    for bad in (False, None, "yes", 1):
        assert judged_analyzer_pair(
            **dict(BASE, space_filter_pinned=bad)) == "refuse_no_space"
        assert analyzer_pair_may_search(
            **dict(BASE, space_filter_pinned=bad)) is False
    for field in ("index_analyzer", "query_analyzer"):
        for bad in ("", " SmartCN ", "smart cn", None, 123, True):
            assert judged_analyzer_pair(
                **dict(BASE, **{field: bad})) is None
    assert judged_analyzer_pair(
        **dict(BASE, declared_asymmetry=123)) is None
    assert analyzer_pair_may_search(
        **dict(BASE, index_analyzer="")) is False
