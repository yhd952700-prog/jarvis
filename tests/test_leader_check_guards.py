"""Leader residual guards (leader-check 20261226).

Election-check judged backend verdict shapes; the leader surface
itself still trusted residual shapes: an acquire backend failure
crashed start_election, re-starting as the same leader reported
True without validating a stolen lease, current_token rode through
expiry / non-leadership, renew accepted a regressed (or zero)
fencing token, the stats-only candidate table gated renewal (a
garbage row silently killed renewal with no demotion/notify),
future heartbeats counted active forever, exploding stats-view
attributes crashed get_stats, and the singleton silently ignored
different valid durations.
"""
import time

import pytest

import src.distribution.election as election_mod
from src.distribution.coordination import FencingToken
from src.distribution.election import LeaderElection, get_leader_election


class _Lease:
    def __init__(self, acquire=(True, FencingToken(7)), validate=True,
                 renew=FencingToken(7), release=True, current=None):
        self._acquire = acquire
        self._validate = validate
        self._renew = renew
        self._release = release
        self._current = current
        self.calls = []

    def acquire(self, owner, ttl):
        self.calls.append(("acquire", owner, ttl))
        if isinstance(self._acquire, Exception):
            raise self._acquire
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


def test_acquire_backend_failure_loses_cleanly():
    election = _election(_Lease(acquire=RuntimeError("backend down")))
    assert election.start_election("node-1") is False
    assert election.is_leader("node-1") is False
    assert election.current_token() is None
    election._stop_renewal()


def test_restart_same_leader_validates_stolen_lease():
    lease = _Lease()
    election = _election(lease)
    events = []
    election.add_listener(lambda cid, ok: events.append((cid, ok)))
    assert election.start_election("node-1") is True
    first_thread = election._renewal_task
    # Still really holding: already-leader, no second thread/acquire.
    assert election.start_election("node-1") is True
    assert election._renewal_task is first_thread
    assert [c for c in lease.calls if c[0] == "acquire"] == [
        ("acquire", "node-1", 60.0)]
    # Lease stolen behind our back: re-start must not claim True on
    # the stale flag; it demotes, notifies, and re-contests (here
    # the backend refuses the fresh acquire, so a clean loss).
    lease._validate = False
    lease._acquire = (False, None)
    assert election.start_election("node-1") is False
    assert election.is_leader("node-1") is False
    assert events[-1] == ("node-1", False)
    election._stop_renewal()
    # Validate backend failure on re-start also fails closed.
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("node-1") is True
    lease._validate = RuntimeError("backend down")
    lease._acquire = (False, None)
    assert election.start_election("node-1") is False
    assert election.is_leader("node-1") is False
    election._stop_renewal()


def test_current_token_only_for_live_leader():
    election = _election()
    assert election.start_election("node-1") is True
    assert election.current_token() == FencingToken(7)
    election._expires_at = time.time() - 1
    assert election.current_token() is None
    election._expires_at = time.time() + 60
    election._is_leader = False
    assert election.current_token() is None
    election._stop_renewal()


def test_renew_token_never_regresses_and_zero_never_crowns():
    for renew in (FencingToken(1), FencingToken(0), 0):
        election = _election(_Lease(renew=renew))
        assert election.start_election("node-1") is True
        assert election.renew_lease("node-1") is False, renew
        assert election.is_leader("node-1") is False, renew
        election._stop_renewal()
    # Equal/greater renew tokens still renew.
    for renew in (FencingToken(7), FencingToken(8)):
        election = _election(_Lease(renew=renew))
        assert election.start_election("node-1") is True
        assert election.renew_lease("node-1") is True, renew
        assert election.current_token() == renew
        election._stop_renewal()
    # Token 0 is never minted (first token is 1): no crown.
    election = _election(_Lease(acquire=(True, FencingToken(0))))
    assert election.start_election("node-1") is False
    assert election.current_token() is None
    election._stop_renewal()


def test_candidate_table_never_gates_renewal_or_counts_future():
    election = _election()
    assert election.start_election("node-1") is True
    # Stats-only table corrupted: renewal is decided by leadership
    # + backend, not by a candidate row.
    election._candidates = {"node-1": "garbage"}
    assert election.renew_lease("node-1") is True
    assert election.is_leader("node-1") is True
    # Future heartbeat is garbage, never active forever.
    election._candidates["ghost"] = {
        "last_heartbeat": time.time() + 10 ** 9}
    stats = election.get_stats()
    assert stats["contestant_count"] == 1
    assert stats["active_contestants"] == 1
    election._stop_renewal()


def test_stats_view_exploding_attributes_read_none():
    class ExplodingHolder:
        @property
        def holder(self):
            raise RuntimeError("boom")

        state = "held"

    class EvilState:
        def __eq__(self, other):
            raise RuntimeError("eq boom")

        __hash__ = object.__hash__

    class EvilView:
        holder = "node-1"
        state = EvilState()

    for view in (ExplodingHolder(), EvilView()):
        election = _election(_Lease(current=view))
        assert election.start_election("node-1") is True
        stats = election.get_stats()
        if isinstance(view, ExplodingHolder):
            assert stats["lease_holder"] is None
            assert stats["lease_state"] == "held"
        else:
            assert stats["lease_holder"] == "node-1"
            assert stats["lease_state"] is None
        election._stop_renewal()


def test_singleton_refuses_different_durations():
    election_mod._default_election = None
    try:
        lease = _Lease()
        first = get_leader_election(
            lease_duration=10000, renewal_deadline=5000, lease=lease)
        assert get_leader_election(
            lease_duration=10000, renewal_deadline=5000,
            lease=lease) is first
        with pytest.raises(ValueError):
            get_leader_election(
                lease_duration=60000, renewal_deadline=1000, lease=lease)
    finally:
        if election_mod._default_election is not None:
            election_mod._default_election._stop_renewal()
        election_mod._default_election = None
