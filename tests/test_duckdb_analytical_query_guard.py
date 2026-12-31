"""DuckDB audit guard: analytical query admission judgement."""
from src.common.analytics_value import (
    analytical_query_may_run,
    judged_analytical_query,
)

GOOD = dict(read_only=True, space_bound=True,
            owner_approved_path=True, remote_endpoint=False,
            extension_install=False,
            extension_owner_confirmed=False,
            row_limit=1000, timeout_seconds=30)


def test_bounded_local_readonly_query_runs():
    assert judged_analytical_query(**GOOD) == "allow_query"
    assert analytical_query_may_run(**GOOD) is True
    confirmed = dict(GOOD, extension_install=True,
                     extension_owner_confirmed=True)
    assert judged_analytical_query(**confirmed) == "allow_query"


def test_refusals_named():
    cases = [
        (dict(read_only=False), "refuse_write_query"),
        (dict(space_bound=False), "refuse_not_space_bound"),
        (dict(owner_approved_path=False),
         "refuse_path_not_owner_approved"),
        (dict(remote_endpoint=True), "refuse_remote_endpoint"),
        (dict(extension_install=True),
         "refuse_extension_unconfirmed"),
        (dict(row_limit=0), "refuse_unbounded_rows"),
        (dict(row_limit=100001), "refuse_unbounded_rows"),
        (dict(timeout_seconds=0), "refuse_unbounded_timeout"),
        (dict(timeout_seconds=301), "refuse_unbounded_timeout"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_analytical_query(**kw) == verdict
        assert analytical_query_may_run(**kw) is False


def test_bounds_edges_run():
    for over in (dict(row_limit=1), dict(row_limit=100000),
                 dict(timeout_seconds=1),
                 dict(timeout_seconds=300)):
        assert judged_analytical_query(**dict(GOOD, **over)) \
            == "allow_query"


def test_garbage_reads_none_never_runs():
    bad = [
        dict(GOOD, read_only=1), dict(GOOD, space_bound="yes"),
        dict(GOOD, owner_approved_path=None),
        dict(GOOD, remote_endpoint=0),
        dict(GOOD, extension_install="no"),
        dict(GOOD, extension_owner_confirmed=1),
        dict(GOOD, row_limit="1000"), dict(GOOD, row_limit=True),
        dict(GOOD, timeout_seconds=30.0),
    ]
    for kw in bad:
        assert judged_analytical_query(**kw) is None
        assert analytical_query_may_run(**kw) is False
