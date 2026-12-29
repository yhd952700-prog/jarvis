from src.common.search_value import (
    deep_paging_may_run,
    judged_deep_paging,
)

BASE = dict(from_offset=0, page_size=20, pit_id=None,
            pit_keep_alive_seconds=None,
            sort_has_unique_tiebreaker=False, use_scroll=False,
            space_filter_pinned=True)
DEEP = dict(BASE, from_offset=20000, pit_id="pit-1",
            pit_keep_alive_seconds=300,
            sort_has_unique_tiebreaker=True)


def test_shallow_window_may_run_without_pit():
    assert judged_deep_paging(**BASE) == "window"
    assert deep_paging_may_run(**BASE) is True
    edge = dict(BASE, from_offset=9980, page_size=20)
    assert judged_deep_paging(**edge) == "window"


def test_deep_paging_needs_pit_search_after_not_window():
    # from+size past the result window is refused, never widened
    over = dict(BASE, from_offset=9981, page_size=20)
    assert judged_deep_paging(**over) == "refuse_deep_window"
    assert deep_paging_may_run(**over) is False
    assert judged_deep_paging(**DEEP) == "pit_search_after"
    assert deep_paging_may_run(**DEEP) is True
    # PIT without a unique sort tiebreaker duplicates/skips hits
    no_tie = dict(DEEP, sort_has_unique_tiebreaker=False)
    assert judged_deep_paging(**no_tie) == "refuse_no_tiebreaker"
    # unbounded PIT keep-alive pins segments forever
    long_pit = dict(DEEP, pit_keep_alive_seconds=86401)
    assert judged_deep_paging(**long_pit) == "refuse_pit_keep_alive"
    zero_pit = dict(DEEP, pit_keep_alive_seconds=0)
    assert judged_deep_paging(**zero_pit) == "refuse_pit_keep_alive"


def test_scroll_and_unpinned_space_never_run():
    assert judged_deep_paging(
        **dict(BASE, use_scroll=True)) == "refuse_scroll_deprecated"
    for bad in (False, None, "yes", 1):
        assert judged_deep_paging(
            **dict(BASE, space_filter_pinned=bad)) == "refuse_no_space"
        assert deep_paging_may_run(
            **dict(BASE, space_filter_pinned=bad)) is False


def test_garbage_never_guesses_a_paging_plan():
    for field in ("from_offset", "page_size"):
        for bad in ("20", True, 1.5, -1, None, float("nan")):
            assert judged_deep_paging(
                **dict(BASE, **{field: bad})) is None
    assert judged_deep_paging(**dict(BASE, page_size=0)) is None
    assert judged_deep_paging(**dict(BASE, page_size=1001)) is None
    assert judged_deep_paging(
        **dict(DEEP, pit_keep_alive_seconds="300")) is None
    assert judged_deep_paging(**dict(DEEP, pit_id=123)) is None
    assert judged_deep_paging(
        **dict(BASE, use_scroll="no")) is None
    assert deep_paging_may_run(**dict(BASE, page_size="20")) is False
