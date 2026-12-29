"""Superset audit guard: dashboard query judgement."""
from src.common.dashboard_value import (
    dashboard_query_may_run,
    judged_dashboard_query,
)

GOOD = dict(source="owner-sales-db", owner_selected=True,
            read_only=True, row_limit=1000, timeout_seconds=30,
            space_isolated=True, labelled=True)


def test_owner_selected_bounded_readonly_query_runs():
    assert judged_dashboard_query(**GOOD) == "allow_query"
    assert dashboard_query_may_run(**GOOD) is True


def test_refusals_named():
    cases = [
        (dict(owner_selected=False),
         "refuse_no_owner_selected_source"),
        (dict(read_only=False), "refuse_write_query"),
        (dict(row_limit=0), "refuse_unbounded_rows"),
        (dict(row_limit=10001), "refuse_unbounded_rows"),
        (dict(timeout_seconds=0), "refuse_unbounded_timeout"),
        (dict(timeout_seconds=61), "refuse_unbounded_timeout"),
        (dict(space_isolated=False), "refuse_cross_space_mix"),
        (dict(labelled=False), "refuse_unlabelled_result"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_dashboard_query(**kw) == verdict
        assert dashboard_query_may_run(**kw) is False


def test_bounds_edges_run():
    for over in (dict(row_limit=1), dict(row_limit=10000),
                 dict(timeout_seconds=1),
                 dict(timeout_seconds=60)):
        assert judged_dashboard_query(**dict(GOOD, **over)) \
            == "allow_query"


def test_garbage_reads_none_never_runs():
    bad = [
        dict(GOOD, source=None), dict(GOOD, source=""),
        dict(GOOD, source="has space"), dict(GOOD, source="x" * 65),
        dict(GOOD, owner_selected=1), dict(GOOD, read_only="yes"),
        dict(GOOD, row_limit="1000"), dict(GOOD, row_limit=True),
        dict(GOOD, timeout_seconds=30.0),
        dict(GOOD, space_isolated=None), dict(GOOD, labelled=0),
    ]
    for kw in bad:
        assert judged_dashboard_query(**kw) is None
        assert dashboard_query_may_run(**kw) is False
