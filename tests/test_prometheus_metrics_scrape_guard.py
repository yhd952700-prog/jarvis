"""Prometheus audit guard: metrics scrape admission judgement."""
from src.common.metrics_value import (
    judged_metrics_scrape,
    metrics_scrape_may_run,
)

GOOD = dict(target_owner_approved=True, space_bound=True,
            high_cardinality_labels=False, remote_write=False,
            remote_write_owner_approved=False,
            series_limit=10000, scrape_interval_seconds=15,
            retention_days=15)


def test_bounded_local_scrape_runs():
    assert judged_metrics_scrape(**GOOD) == "allow_scrape"
    assert metrics_scrape_may_run(**GOOD) is True
    approved = dict(GOOD, remote_write=True,
                    remote_write_owner_approved=True)
    assert judged_metrics_scrape(**approved) == "allow_scrape"


def test_refusals_named():
    cases = [
        (dict(target_owner_approved=False),
         "refuse_target_not_owner_approved"),
        (dict(space_bound=False), "refuse_not_space_bound"),
        (dict(high_cardinality_labels=True),
         "refuse_high_cardinality_labels"),
        (dict(remote_write=True), "refuse_remote_write_unapproved"),
        (dict(series_limit=0), "refuse_unbounded_series"),
        (dict(series_limit=100001), "refuse_unbounded_series"),
        (dict(scrape_interval_seconds=4),
         "refuse_unbounded_interval"),
        (dict(scrape_interval_seconds=3601),
         "refuse_unbounded_interval"),
        (dict(retention_days=0), "refuse_unbounded_retention"),
        (dict(retention_days=91), "refuse_unbounded_retention"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_metrics_scrape(**kw) == verdict
        assert metrics_scrape_may_run(**kw) is False


def test_bounds_edges_run():
    for over in (dict(series_limit=1), dict(series_limit=100000),
                 dict(scrape_interval_seconds=5),
                 dict(scrape_interval_seconds=3600),
                 dict(retention_days=1), dict(retention_days=90)):
        assert judged_metrics_scrape(**dict(GOOD, **over)) \
            == "allow_scrape"


def test_garbage_reads_none_never_runs():
    bad = [
        dict(GOOD, target_owner_approved=1),
        dict(GOOD, space_bound="yes"),
        dict(GOOD, high_cardinality_labels=None),
        dict(GOOD, remote_write=0),
        dict(GOOD, remote_write_owner_approved="no"),
        dict(GOOD, series_limit="10000"),
        dict(GOOD, series_limit=True),
        dict(GOOD, scrape_interval_seconds=15.0),
        dict(GOOD, retention_days=None),
    ]
    for kw in bad:
        assert judged_metrics_scrape(**kw) is None
        assert metrics_scrape_may_run(**kw) is False
