"""Election residual guards b (election-check-b 20261227).

Election/leader checks judged backend verdicts; residual surfaces
still trusted garbage: backend/listener exception text (secrets)
rode into logs, renewal_deadline >= lease_duration let the lease
expire before the first renewal, a re-election acquire could crown
a regressed fencing token, current_token kept presenting the old
token after the lease was stolen behind our back, a tampered
singleton crashed get_leader_election, and tampered renewal-thread
state crashed step_down.
"""
import logging
import time

import pytest

import src.distribution.election as election_mod
from src.distribution.coordination import FencingToken
from src.distribution.election import LeaderElection, get_leader_election


class _Lease:
    def __init__(self, acquire=(True, FencingToken(7)), validate=True,
                 renew=None, release=True, current=None):
        self._acquire = acquire
        self._validate = validate
        self._renew = renew
        self._release = release
        self._current = current
        self.acquire_calls = 0

    def acquire(self, owner, ttl):
        self.acquire_calls += 1
        value = self._acquire
        if isinstance(value, list):
            value = value[min(self.acquire_calls - 1, len(value) - 1)]
        if isinstance(value, Exception):
            raise value
        return value

    def validate(self, owner, token):
        if isinstance(self._validate, Exception):
            raise self._validate
        return self._validate

    def renew(self, owner, token, ttl):
        if isinstance(self._renew, Exception):
            raise self._renew
        return token if self._renew is None else self._renew

    def release(self, owner, token):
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


def test_backend_and_listener_exception_text_never_logged(caplog):
    secret = "api_key=SECRET-TEST-ONLY"
    election = _election(_Lease(acquire=RuntimeError(secret)))
    with caplog.at_level(logging.DEBUG,
                         logger="src.distribution.election"):
        assert election.start_election("node-1") is False
    assert secret not in caplog.text
    assert "RuntimeError" in caplog.text

    caplog.clear()
    election = _election()
    election.add_listener(
        lambda who, flag: (_ for _ in ()).throw(
            RuntimeError("token=SECRET999")))
    with caplog.at_level(logging.DEBUG,
                         logger="src.distribution.election"):
        assert election.start_election("node-1") is True
    assert "SECRET999" not in caplog.text
    election.step_down("node-1")


def test_renewal_interval_never_outlives_lease():
    # lease 400ms, renewal_deadline 5s: renewal must still land
    # before expiry instead of flapping leaderless.
    election = LeaderElection(
        lease_duration=400, renewal_deadline=5000,
        session_ttl=20000, lease=_Lease())
    assert election.start_election("node-1") is True
    try:
        time.sleep(0.65)
        assert election.is_leader("node-1") is True
    finally:
        election.step_down("node-1")


def test_acquire_token_never_regresses_across_reelection():
    lease = _Lease(acquire=[(True, FencingToken(5)),
                            (True, FencingToken(2)),
                            (True, FencingToken(5)),
                            (True, FencingToken(6))])
    election = _election(lease)
    assert election.start_election("node-1") is True
    assert election.step_down("node-1") is True
    # Regressed and replayed tokens never crown again.
    assert election.start_election("node-1") is False
    assert election.current_token() is None
    assert election.start_election("node-1") is False
    assert election.start_election("node-1") is True
    assert election.current_token() == FencingToken(6)
    election.step_down("node-1")


def test_current_token_validates_stolen_lease():
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("node-1") is True
    assert election.current_token() == FencingToken(7)
    lease._validate = False  # stolen behind our back
    assert election.current_token() is None
    assert election.is_leader("node-1") is False
    # Backend failure also fails closed, never presents stale token.
    lease2 = _Lease()
    election2 = _election(lease2)
    assert election2.start_election("node-1") is True
    lease2._validate = RuntimeError("backend down SECRET")
    assert election2.current_token() is None


def test_tampered_singleton_refused_not_crash(monkeypatch):
    monkeypatch.setattr(election_mod, "_default_election", object())
    with pytest.raises(ValueError):
        get_leader_election()
    monkeypatch.setattr(election_mod, "_default_election", "garbage")
    with pytest.raises(ValueError):
        get_leader_election(lease=_Lease())


def test_tampered_renewal_state_never_crashes_step_down():
    election = _election()
    assert election.start_election("node-1") is True
    election._renewal_generation = {"x": 1}
    election._stop_event = object()
    election._renewal_task = object()
    assert election.step_down("node-1") is True
    # And a fresh election on the same instance still works.
    lease = _Lease(acquire=[(True, FencingToken(7)),
                            (True, FencingToken(8))])
    election2 = _election(lease)
    assert election2.start_election("node-1") is True
    election2._renewal_generation = [1]
    election2._stop_event = None
    assert election2.step_down("node-1") is True
    assert election2.start_election("node-1") is True
    election2.step_down("node-1")
