"""Uptime Kuma patrol audit guard: uptime monitor admission."""
from src.common.monitor_value import (
    judged_uptime_monitor,
    uptime_monitor_may_run,
)

GOOD = dict(space="ops", monitor_kind="https",
            target_owner_approved=True, interval_seconds=60,
            timeout_seconds=10, retries=2,
            credentials_in_target=False, private_target=False,
            private_owner_approved=False,
            notify_external=False, notify_owner_approved=False,
            public_status_page=False,
            status_page_owner_approved=False)


def test_bounded_local_monitor_runs():
    assert judged_uptime_monitor(**GOOD) == "allow_monitor"
    assert uptime_monitor_may_run(**GOOD) is True
    approved = dict(GOOD, notify_external=True,
                    notify_owner_approved=True,
                    public_status_page=True,
                    status_page_owner_approved=True,
                    private_target=True,
                    private_owner_approved=True)
    assert judged_uptime_monitor(**approved) == "allow_monitor"


def test_refusals_named():
    cases = [
        (dict(space=""), "refuse_unnamed_space"),
        (dict(monitor_kind="steam"), "refuse_unregistered_kind"),
        (dict(target_owner_approved=False),
         "refuse_target_not_owner_approved"),
        (dict(credentials_in_target=True),
         "refuse_credentials_in_target"),
        (dict(private_target=True), "refuse_private_unapproved"),
        (dict(interval_seconds=19), "refuse_unbounded_interval"),
        (dict(interval_seconds=86401),
         "refuse_unbounded_interval"),
        (dict(timeout_seconds=60), "refuse_timeout_not_below_interval"),
        (dict(retries=11), "refuse_unbounded_retries"),
        (dict(notify_external=True), "refuse_notify_unapproved"),
        (dict(public_status_page=True),
         "refuse_status_page_unapproved"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_uptime_monitor(**kw) == verdict
        assert uptime_monitor_may_run(**kw) is False


def test_bounds_edges_run():
    for over in (dict(interval_seconds=20, timeout_seconds=19),
                 dict(interval_seconds=86400),
                 dict(retries=0), dict(retries=10),
                 dict(monitor_kind="push"),
                 dict(monitor_kind="dns")):
        assert judged_uptime_monitor(**dict(GOOD, **over)) \
            == "allow_monitor"


def test_garbage_reads_none_never_runs():
    bad = [
        dict(GOOD, space=None),
        dict(GOOD, monitor_kind=7),
        dict(GOOD, target_owner_approved=1),
        dict(GOOD, interval_seconds=True),
        dict(GOOD, timeout_seconds=10.0),
        dict(GOOD, retries="2"),
        dict(GOOD, notify_external=None),
        dict(GOOD, public_status_page="yes"),
    ]
    for kw in bad:
        assert judged_uptime_monitor(**kw) is None
        assert uptime_monitor_may_run(**kw) is False


def test_blind_draw_seed20261229d():
    # Blind draw: 20s floor + push kind runs; 19s refuses.
    kw = dict(GOOD, monitor_kind="push", interval_seconds=20,
              timeout_seconds=5)
    assert judged_uptime_monitor(**kw) == "allow_monitor"
    kw = dict(kw, interval_seconds=19)
    assert judged_uptime_monitor(**kw) \
        == "refuse_unbounded_interval"
