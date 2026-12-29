"""PostHog audit guard: session replay capture admission."""
from src.common.analytics_value import (
    judged_session_replay_capture,
    session_replay_may_capture,
)

GOOD = dict(owner_opt_in=True, mask_inputs=True, mask_text=True,
            network_bodies=False, console_capture=False,
            retention_days=30, space_bound=True)


def test_masked_opt_in_bounded_replay_captures():
    assert judged_session_replay_capture(**GOOD) == \
        "allow_masked_replay"
    assert session_replay_may_capture(**GOOD) is True
    kw = dict(GOOD, retention_days=1)
    assert judged_session_replay_capture(**kw) == \
        "allow_masked_replay"


def test_unmasked_or_unconsented_refused_by_name():
    cases = [
        (dict(owner_opt_in=False), "refuse_no_owner_opt_in"),
        (dict(mask_inputs=False), "refuse_unmasked_inputs"),
        (dict(mask_text=False), "refuse_unmasked_text"),
        (dict(network_bodies=True), "refuse_network_bodies"),
        (dict(console_capture=True), "refuse_console_capture"),
        (dict(space_bound=False), "refuse_not_space_bound"),
        (dict(retention_days=31), "refuse_retention_unbounded"),
        (dict(retention_days=0), "refuse_retention_unbounded"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_session_replay_capture(**kw) == verdict
        assert session_replay_may_capture(**kw) is False


def test_garbage_reads_none_never_captures():
    bad = [
        dict(GOOD, owner_opt_in=1), dict(GOOD, owner_opt_in="yes"),
        dict(GOOD, mask_inputs=None), dict(GOOD, mask_text=0),
        dict(GOOD, network_bodies="no"),
        dict(GOOD, console_capture=None),
        dict(GOOD, space_bound="true"),
        dict(GOOD, retention_days=True),
        dict(GOOD, retention_days="30"),
        dict(GOOD, retention_days=30.0),
        dict(GOOD, retention_days=None),
    ]
    for kw in bad:
        assert judged_session_replay_capture(**kw) is None
        assert session_replay_may_capture(**kw) is False
