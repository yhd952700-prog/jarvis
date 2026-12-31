"""Umami audit guard: cookieless visitor counting admission."""
from src.common.analytics_value import (
    judged_cookieless_visitor_count,
    visitor_may_be_counted,
)

GOOD = dict(owner_opt_in=True, cookies=False,
            raw_ip_stored=False, fingerprinting=False,
            cross_site_tracking=False, salt_rotates=True,
            do_not_track_respected=True, space_bound=True,
            retention_days=90)


def test_cookieless_rotating_hash_counts():
    assert judged_cookieless_visitor_count(**GOOD) == \
        "allow_cookieless_count"
    assert visitor_may_be_counted(**GOOD) is True
    kw = dict(GOOD, retention_days=1)
    assert judged_cookieless_visitor_count(**kw) == \
        "allow_cookieless_count"


def test_tracking_or_unconsented_refused_by_name():
    cases = [
        (dict(owner_opt_in=False), "refuse_no_owner_opt_in"),
        (dict(cookies=True), "refuse_cookies"),
        (dict(raw_ip_stored=True), "refuse_raw_ip_stored"),
        (dict(fingerprinting=True), "refuse_fingerprinting"),
        (dict(cross_site_tracking=True),
         "refuse_cross_site_tracking"),
        (dict(salt_rotates=False), "refuse_salt_never_rotates"),
        (dict(do_not_track_respected=False),
         "refuse_do_not_track_ignored"),
        (dict(space_bound=False), "refuse_not_space_bound"),
        (dict(retention_days=366), "refuse_retention_unbounded"),
        (dict(retention_days=0), "refuse_retention_unbounded"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_cookieless_visitor_count(**kw) == verdict
        assert visitor_may_be_counted(**kw) is False


def test_garbage_reads_none_never_counts():
    bad = [
        dict(GOOD, owner_opt_in=1), dict(GOOD, cookies="no"),
        dict(GOOD, raw_ip_stored=None),
        dict(GOOD, fingerprinting=0),
        dict(GOOD, cross_site_tracking="false"),
        dict(GOOD, salt_rotates=None),
        dict(GOOD, do_not_track_respected="yes"),
        dict(GOOD, space_bound=1),
        dict(GOOD, retention_days=True),
        dict(GOOD, retention_days="90"),
        dict(GOOD, retention_days=90.0),
        dict(GOOD, retention_days=None),
    ]
    for kw in bad:
        assert judged_cookieless_visitor_count(**kw) is None
        assert visitor_may_be_counted(**kw) is False
