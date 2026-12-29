"""Qdrant audit guard: payload filter + Space isolation judgement."""
from src.common.vector_value import judged_payload_filter, payload_filter_may_search

SPACE = "space-a"
GOOD = {"must": [{"key": "space_id", "match": SPACE},
                 {"key": "kind", "match": "note"}],
        "must_not": [{"key": "deleted", "match": True}]}


def test_exact_filter_with_space_must_passes():
    out = judged_payload_filter(GOOD, SPACE)
    assert out is not None and payload_filter_may_search(GOOD, SPACE)


def test_missing_or_wrong_space_refused():
    assert judged_payload_filter({"must": [{"key": "kind", "match": "note"}]}, SPACE) is None
    wrong = {"must": [{"key": "space_id", "match": "space-b"}]}
    assert judged_payload_filter(wrong, SPACE) is None
    # space only in should/must_not never isolates
    soft = {"should": [{"key": "space_id", "match": SPACE}]}
    assert judged_payload_filter(soft, SPACE) is None


def test_garbage_clauses_refused():
    for bad in (None, "must", {"must": "x"}, {"must": [{"key": "space_id"}]},
                {"must": [{"key": "space_id", "match": SPACE, "extra": 1}]},
                {"MUST": [{"key": "space_id", "match": SPACE}]},
                {"must": [{"key": "space id", "match": SPACE}]},
                {"must": [{"key": "space_id", "match": [SPACE]}]},
                {"must": [{"key": "space_id", "match": SPACE}], "bogus": []}):
        assert judged_payload_filter(bad, SPACE) is None, bad
    assert judged_payload_filter(GOOD, "") is None
    assert judged_payload_filter(GOOD, None) is None


def test_unbounded_refused():
    many = {"must": [{"key": "space_id", "match": SPACE}] +
            [{"key": f"k{i}", "match": i} for i in range(64)]}
    assert judged_payload_filter(many, SPACE) is None
