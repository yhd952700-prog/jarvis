from src.common.search_value import (
    judged_phased_ranking,
    phased_ranking_may_run,
)

BASE = dict(candidates=5000, rerank_count=100, global_count=20,
            space_id="space-1")


def test_bounded_phases_may_run():
    assert judged_phased_ranking(**BASE) == "phased"
    assert phased_ranking_may_run(**BASE) is True
    assert judged_phased_ranking(
        **{**BASE, "rerank_count": 0, "global_count": 0}
    ) == "first_phase_only"


def test_expensive_phase_never_exceeds_cheap_phase():
    # rerank/global counts larger than the phase before them would
    # run the costly model on hits the cheap phase never produced.
    assert judged_phased_ranking(
        **{**BASE, "rerank_count": 5001}) == "refuse_rerank_exceeds"
    assert judged_phased_ranking(
        **{**BASE, "global_count": 101}) == "refuse_global_exceeds"
    assert phased_ranking_may_run(
        **{**BASE, "rerank_count": 5001}) is False
    # unbounded rerank is a cost blow-up, not a ranking choice
    assert judged_phased_ranking(
        candidates=10 ** 7, rerank_count=10 ** 6, global_count=20,
        space_id="s") == "refuse_rerank_unbounded"


def test_space_and_candidates_are_mandatory():
    for bad_space in ("", None, 123):
        assert judged_phased_ranking(
            **{**BASE, "space_id": bad_space}) == "refuse_no_space"
    assert judged_phased_ranking(
        **{**BASE, "candidates": 0}) == "refuse_no_candidates"
    assert phased_ranking_may_run(
        **{**BASE, "candidates": 0}) is False


def test_garbage_counts_never_guess_a_plan():
    for field in ("candidates", "rerank_count", "global_count"):
        for bad in ("100", True, 1.5, -1, None, float("nan")):
            assert judged_phased_ranking(
                **{**BASE, field: bad}) is None
            assert phased_ranking_may_run(
                **{**BASE, field: bad}) is False
