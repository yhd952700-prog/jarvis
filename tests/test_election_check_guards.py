"""Election residual guards (election-check 20261226).

Expiry-check judged election durations/mutated expiry and lease-check
judged distributed-lease acquire shapes; the election layer itself
still trusted backend verdict shapes: acquire ok="false" crowned a
leader, garbage tokens crashed or coerced (True->1, 1.5->1),
validate="false" kept leadership, release=False still reported a
clean step-down, stats reported a stale leader and crashed on
garbage rows/views, and re-starting on one instance spawned a second
renewal thread / corrupted the leader flag.
"""
import time

import pytest

from src.distribution.coordination import FencingToken, LeaseView
from src.distribution.election import LeaderElection


class _Lease:
    def __init__(self, acquire=(True, FencingToken(7)), validate=True,
                 renew=FencingToken(7), release=True, current=None):
        self._acquire = acquire
        self._validate = validate
        self._renew = renew
        self._release = release
        self._current = current if current is not None else LeaseView(
            "el", "node-1", FencingToken(7), None, None, None, 1, "held")
        self.calls = []

    def acquire(self, owner, ttl):
        self.calls.append(("acquire", owner, ttl))
        return self._acquire

    def validate(self, owner, token):
        self.calls.append(("validate", owner, token))
        if isinstance(self._validate, Exception):
            raise self._validate
        return self._validate

    def renew(self, owner, token, ttl):
        self.calls.append(("renew", owner, token, ttl))
        if isinstance(self._renew, Exception):
            raise self._renew
        return self._renew

    def release(self, owner, token):
        self.calls.append(("release", owner, token))
        if isinstance(self._release, Exception):
            raise self._release
        return self._release

    def current(self):
        if isinstance(self._current, Exception):
            raise self._current
        return self._current


def _election(lease=None, **kw):
    kw.setdefault("lease_duration", 60000)
    kw.setdefault("renewal_deadline", 60000)
    return LeaderElection(lease=lease or _Lease(), **kw)


def test_acquire_verdict_garbage_never_crowns_leader():
    for acquire in (("false", FencingToken(7)), (1, FencingToken(7)),
                    (True, "banana"), (True, True), (True, -3),
                    (True, 1.5), (True, [7]), (True, None),
                    (False, FencingToken(7)), "yes", (True,), None):
        election = _election(_Lease(acquire=acquire))
        assert election.start_election("node-1") is False, acquire
        assert election.is_leader("node-1") is False, acquire
        assert election.current_token() is None, acquire
        election._stop_renewal()
    # A real verdict still crowns, int token included.
    election = _election(_Lease(acquire=(True, 7)))
    assert election.start_election("node-1") is True
    assert election.current_token() == FencingToken(7)
    election._stop_renewal()


def test_contestant_identity_judged_and_canonical():
    lease = _Lease()
    election = _election(lease)
    # Whitespace variant is the same contestant the lease holds.
    assert election.start_election(" node-1 ") is True
    assert lease.calls[0][1] == "node-1"
    assert election.is_leader("node-1") is True
    assert election.is_leader(" node-1 ") is True
    election._stop_renewal()
    for cid in ("node\n1", "node|1", "x" * 300, ["node-1"], None, 123, ""):
        lease = _Lease()
        election = _election(lease)
        with pytest.raises(ValueError):
            election.start_election(cid)
        assert lease.calls == [], cid
        assert election._candidates == {}, cid
    # Garbage ids on the read/renew/step surfaces never crash.
    election = _election()
    assert election.start_election("node-1") is True
    assert election.renew_lease(["node-1"]) is False
    assert election.step_down(["node-1"]) is False
    assert election.is_leader(["node-1"]) is False
    assert election.is_leader("node-1") is True  # not demoted by garbage
    election._stop_renewal()


def test_validate_and_renew_verdicts_fail_closed():
    for validate in ("false", 1, None, RuntimeError("backend down")):
        election = _election(_Lease(validate=validate))
        assert election.start_election("node-1") is True
        assert election.is_leader("node-1") is False, validate
        election._stop_renewal()
    for renew in ("false", True, "banana", -1, 1.5, None,
                  RuntimeError("backend down")):
        election = _election(_Lease(renew=renew))
        assert election.start_election("node-1") is True
        assert election.renew_lease("node-1") is False, renew
        assert election.is_leader("node-1") is False, renew
        election._stop_renewal()
    election = _election(_Lease(renew=FencingToken(8)))
    assert election.start_election("node-1") is True
    assert election.renew_lease("node-1") is True
    assert election.current_token() == FencingToken(8)
    election._stop_renewal()


def test_step_down_reports_only_a_real_release():
    events = []
    election = _election(_Lease(release=False))
    election.add_listener(lambda cid, ok: events.append((cid, ok)))
    assert election.start_election("node-1") is True
    # Release refused: no clean step-down lie, still the holder, retryable.
    assert election.step_down("node-1") is False
    assert election.is_leader("node-1") is True
    assert ("node-1", False) not in events
    election._lease._release = RuntimeError("backend down")
    assert election.step_down("node-1") is False
    assert election.is_leader("node-1") is True
    election._lease._release = True
    assert election.step_down("node-1") is True
    assert election.is_leader("node-1") is False
    assert events[-1] == ("node-1", False)


def test_stats_never_stale_leader_or_garbage_crash():
    election = _election()
    assert election.start_election("node-1") is True
    election._expires_at = time.time() - 10
    stats = election.get_stats()
    assert stats["is_leader"] is False
    assert stats["leader_id"] is None
    assert stats["token"] is None
    election._stop_renewal()

    election = _election(_Lease(current=LeaseView(
        "el", ["node-1"], "banana", None, None, None, 1, ["held"])))
    assert election.start_election("node-1") is True
    election._candidates["junk"] = "banana"
    election._candidates["junk2"] = {"last_heartbeat": "banana"}
    election._candidates[123] = {"last_heartbeat": time.time()}
    stats = election.get_stats()
    assert stats["is_leader"] is True
    assert stats["lease_holder"] is None
    assert stats["lease_state"] is None
    assert stats["contestant_count"] == 1
    assert stats["active_contestants"] == 1
    election._stop_renewal()

    election = _election(_Lease(current=RuntimeError("backend down")))
    assert election.start_election("node-1") is True
    stats = election.get_stats()
    assert stats["lease_holder"] is None
    assert stats["lease_state"] is None
    election._stop_renewal()


def test_restart_same_instance_keeps_one_leader_one_thread():
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("node-1") is True
    first_thread = election._renewal_task
    # Same contestant again: already leader, no second renewal thread.
    assert election.start_election("node-1") is True
    assert election._renewal_task is first_thread
    # Another contestant on the same instance cannot corrupt the flag.
    lease._acquire = (False, None)
    assert election.start_election("node-2") is False
    assert election.is_leader("node-1") is True
    assert election.get_stats()["is_leader"] is True
    election._stop_renewal()


def test_injected_lease_and_listeners_judged():
    for bad in ("banana", object(), 123):
        with pytest.raises(ValueError):
            _election(bad)
    election = _election()
    with pytest.raises(ValueError):
        election.add_listener("banana")
    events = []
    listener = lambda cid, ok: events.append((cid, ok))  # noqa: E731
    election.add_listener(listener)
    election.add_listener(listener)  # duplicate registration notifies once
    assert election.start_election("node-1") is True
    assert events == [("node-1", True)]
    election.remove_listener(["garbage"])  # never crashes
    election._stop_renewal()
    # Mutated identity/token garbage demotes instead of riding through.
    election = _election()
    assert election.start_election("node-1") is True
    election._token = "banana"
    assert election.current_token() is None
    assert election.is_leader("node-1") is False
    election._stop_renewal()
