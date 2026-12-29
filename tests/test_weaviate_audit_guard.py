from src.common.vector_value import hybrid_may_search, judged_hybrid_alpha

BASE = dict(alpha=0.5, space_id="space-1", has_keyword=True, has_vector=True)


def test_exact_alpha_hybrid_may_search():
    assert judged_hybrid_alpha(**BASE) == "hybrid"
    assert hybrid_may_search(**BASE) is True
    assert judged_hybrid_alpha(**{**BASE, "alpha": 0}) == "keyword_only"
    assert judged_hybrid_alpha(**{**BASE, "alpha": 1}) == "vector_only"


def test_missing_side_never_fuses():
    assert judged_hybrid_alpha(**{**BASE, "has_keyword": False}) == "refuse_no_keyword"
    assert judged_hybrid_alpha(**{**BASE, "has_vector": False}) == "refuse_no_vector"
    assert hybrid_may_search(**{**BASE, "has_keyword": False}) is False
    # pure modes need only their own side
    assert judged_hybrid_alpha(alpha=0, space_id="s", has_keyword=True,
                               has_vector=False) == "keyword_only"
    assert judged_hybrid_alpha(alpha=1, space_id="s", has_keyword=False,
                               has_vector=True) == "vector_only"


def test_space_filter_is_mandatory():
    for bad_space in ("", None, 123):
        assert judged_hybrid_alpha(**{**BASE, "space_id": bad_space}) == "refuse_no_space"
        assert hybrid_may_search(**{**BASE, "space_id": bad_space}) is False


def test_garbage_alpha_never_guesses_fusion():
    for bad in (-0.1, 1.1, "0.5", True, float("nan"), float("inf"), None):
        assert judged_hybrid_alpha(**{**BASE, "alpha": bad}) is None
        assert hybrid_may_search(**{**BASE, "alpha": bad}) is False
    assert judged_hybrid_alpha(**{**BASE, "has_keyword": "yes"}) is None
