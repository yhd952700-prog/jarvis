"""PansaLegrand/open-source-skydive audit guard (2026-12-29).

Learned: single-use action permits with a last-moment recheck --
a permit issued against one observation must not run after cancel,
after the observation goes stale, after the target changes, twice,
or past expiry; an unclear readback pauses instead of retrying.
"""
from src.common.permit_value import (
    permit_may_run,
    permit_record_or_none,
    settle_verdict,
)

BASE = {
    "permit_id": "p1",
    "action": "click",
    "target_id": "row-blue",
    "observation_id": "obs-7",
    "issued_at": 100.0,
    "expires_at": 120.0,
    "consumed": False,
}


def _may(**over):
    facts = {
        "now": 110.0,
        "cancelled": False,
        "observation_id": "obs-7",
        "target_id": "row-blue",
    }
    facts.update(over)
    return permit_may_run(BASE, **facts)


def test_fresh_permit_may_run_once():
    assert permit_record_or_none(BASE) is not None
    assert _may() is True
    assert _may(consumed=True) is False


def test_last_moment_recheck_refuses_stale():
    assert _may(cancelled=True) is False
    assert _may(observation_id="obs-8") is False
    assert _may(target_id="row-green") is False
    assert _may(now=120.0) is False
    assert _may(now=99.0) is False


def test_garbage_never_may_run():
    for bad in (None, {}, "p1", {**BASE, "consumed": "false"},
                {**BASE, "expires_at": "soon"},
                {**BASE, "action": ""},
                {**BASE, "observation_id": None}):
        assert permit_record_or_none(bad) is None
        assert permit_may_run(bad, now=110.0, cancelled=False,
                              observation_id="obs-7",
                              target_id="row-blue") is False
    assert _may(now="110") is False
    assert _may(cancelled="false") is False


def test_unclear_readback_pauses_never_retries():
    assert settle_verdict(True) == "verified"
    assert settle_verdict(False) == "pause"
    assert settle_verdict(None) == "pause"
    assert settle_verdict("yes") == "pause"
