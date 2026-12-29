from src.common.search_value import (
    judged_typo_tolerance,
    typo_search_may_run,
)


def test_allowance_scales_with_token_length():
    judged = judged_typo_tolerance(
        ["cat", "phone", "smartphone"], num_typos=2,
        space_filter_pinned=True)
    # Short tokens get no typos: 1 edit on "cat" is a different word.
    assert judged["allowances"] == [0, 1, 2]
    assert judged["num_typos"] == 2
    assert judged["prefix_last"] is False


def test_num_typos_capped_at_two_and_exact_is_allowed():
    assert judged_typo_tolerance(
        ["smartphone"], num_typos=3,
        space_filter_pinned=True) is None
    judged = judged_typo_tolerance(
        ["cat"], num_typos=0, space_filter_pinned=True)
    assert judged["allowances"] == [0]
    # Demanding typos where every token is too short is refused,
    # never silently widened into noise matches.
    assert judged_typo_tolerance(
        ["cat", "dog"], num_typos=2,
        space_filter_pinned=True) is None


def test_prefix_only_on_last_token():
    judged = judged_typo_tolerance(
        ["smart", "phon"], num_typos=1, prefix_last=True,
        space_filter_pinned=True)
    assert judged["prefix_last"] is True
    # A 1-char last token as prefix matches half the index: refuse.
    assert judged_typo_tolerance(
        ["smart", "p"], num_typos=1, prefix_last=True,
        space_filter_pinned=True) is None


def test_garbage_and_unpinned_space_never_search():
    base = dict(num_typos=1, space_filter_pinned=True)
    for bad in (None, "", "smartphone", [], [""], ["  "], [1],
                [None], ["x" * 65], ["ok"] * 17):
        assert judged_typo_tolerance(bad, **base) is None
    assert judged_typo_tolerance(
        ["smartphone"], num_typos=True,
        space_filter_pinned=True) is None
    assert judged_typo_tolerance(
        ["smartphone"], num_typos=-1,
        space_filter_pinned=True) is None
    assert judged_typo_tolerance(
        ["smartphone"], num_typos=1,
        space_filter_pinned=False) is None
    assert judged_typo_tolerance(
        ["smartphone"], num_typos=1, prefix_last="yes",
        space_filter_pinned=True) is None
    assert typo_search_may_run(["smartphone"], **base) is True
    assert typo_search_may_run(
        ["smartphone"], num_typos=9,
        space_filter_pinned=True) is False
