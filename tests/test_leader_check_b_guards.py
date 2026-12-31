"""Leader-check b guards (20261227): residual leader shapes.

Probe-proved: a fencing-regressed acquire reported a clean loss
while still holding the backend lease (blocking every other
contestant until expiry); tampered stop-event/task state crashed
step_down/is_leader with raw exception text; an exploding lease
property crashed construction raw instead of the neutral refusal;
a listener stepping down during become-leader still made
start_election report True; a stale demote cleared a newer term's
leader while the backend lease stayed held; renew after local
expiry resurrected an expired term on the same token instead of
demoting like is_leader/current_token do.
"""
import time

import pytest

from src.distribution.election import LeaderElection


class _Lease:
    def __init__(self, seq=None):
        self.holder = None
        self.token = 0
        self.seq = list(seq) if seq else None
        self.released = []

    def acquire(self, who, ttl):
        if self.seq:
            self.holder = who
            self.token = self.seq.pop(0)
            return (True, self.token)
        if self.holder and self.holder != who:
            return (False, None)
        self.holder = who
        self.token += 1
        return (True, self.token)

    def validate(self, who, tok):
        return self.holder == who and int(tok) == self.token

    def renew(self, who, tok, ttl):
        return self.token if self.validate(who, tok) else None

    def release(self, who, tok):
        self.released.append((who, int(tok)))
        if self.validate(who, tok):
            self.holder = None
            return True
        return False

    def current(self):
        return None


def _election(lease):
    return LeaderElection(lease=lease, renewal_deadline=60000)


def test_regressed_acquire_releases_backend_lease():
    lease = _Lease(seq=[5, 2])
    election = _election(lease)
    assert election.start_election("a") is True
    assert election.step_down("a") is True
    assert election.start_election("a") is False
    # Clean loss must not keep holding the backend lease.
    assert lease.holder is None
    assert ("a", 2) in lease.released
    assert election.is_leader("a") is False


def test_tampered_stop_event_and_task_never_crash():
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("a") is True

    class BoomEvent:
        def set(self):
            raise RuntimeError("secret-event")

    election._stop_event = BoomEvent()
    assert election.step_down("a") is True
    assert lease.holder is None

    lease2 = _Lease()
    election2 = _election(lease2)
    assert election2.start_election("a") is True
    lease2.holder = "other"

    class BoomTask:
        def is_alive(self):
            raise RuntimeError("secret-task")

        def join(self, timeout=None):
            raise RuntimeError("secret-join")

    election2._renewal_task = BoomTask()
    assert election2.is_leader("a") is False


def test_exploding_lease_property_refused_neutrally():
    class EvilLease:
        @property
        def acquire(self):
            raise RuntimeError("secret-lease")

        def validate(self, *args):
            return True

        def renew(self, *args):
            return 1

        def release(self, *args):
            return True

    with pytest.raises(ValueError) as caught:
        LeaderElection(lease=EvilLease())
    assert "secret-lease" not in str(caught.value)


def test_listener_step_down_during_become_reports_loss():
    lease = _Lease()
    election = _election(lease)

    def listener(who, is_leader):
        if is_leader:
            election.step_down(who)

    election.add_listener(listener)
    assert election.start_election("a") is False
    assert election.is_leader("a") is False
    assert lease.holder is None


def test_stale_demote_never_clears_newer_term():
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("a") is True
    real_validate = lease.validate

    def swapping_validate(who, tok):
        # A newer term takes over while the old term's
        # current_token validation is in flight.
        lease.holder = "b"
        lease.token = 9
        election._is_leader = True
        election._leader_id = "b"
        election._token = 9
        election._expires_at = time.time() + 60
        return False

    lease.validate = swapping_validate
    assert election.current_token() is None
    lease.validate = real_validate
    # The stale demote must not clear term b.
    assert election.is_leader("b") is True
    assert int(election.current_token()) == 9
    election._stop_renewal()


def test_renew_after_local_expiry_demotes_not_resurrects():
    lease = _Lease()
    election = _election(lease)
    assert election.start_election("a") is True
    election._expires_at = time.time() - 10
    assert election.renew_lease("a") is False
    assert election.is_leader("a") is False
    assert election.current_token() is None
