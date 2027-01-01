"""I/J v75: thread-start failure left false state on three faces.

Probe-measured before the fix: ExportPool.submit raised
"can't start new thread" AFTER enqueueing (pending=1, dead
thread counted as worker), so a task the caller was told had
failed later ran anyway on the next submit; context-compression
prewarm set _prewarmed=True before starting, so one failed start
permanently disabled prewarm and raised into the caller; leader
election _start_renewal raised through _become_leader after the
leader flag was set, leaving a dead renewal task and no notify.
Start failure now refuses/rolls back cleanly on all three faces
and every face can retry.
"""
import threading
from unittest import mock

import pytest


def _fail_start(self):
    raise RuntimeError("can't start new thread")


def _patch_start_failure():
    # Patch start() itself, not the Thread class: replacing the
    # class would also break isinstance registries under test.
    return mock.patch.object(threading.Thread, "start", _fail_start)


def test_export_submit_start_failure_enqueues_nothing():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=1, max_queue=4)
    ran = []
    with _patch_start_failure(), pytest.raises(
            RuntimeError, match="cannot start"):
        pool.submit(lambda: ran.append(1))
    assert pool.pending == 0
    assert pool.live_workers == 0
    assert pool.worker_history == []
    # Retry succeeds and the refused task never ran.
    assert pool.submit(lambda: 7).result(timeout=5) == 7
    assert ran == []
    pool.shutdown()


def test_export_submit_rides_live_worker_when_extra_spawn_fails():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=2, max_queue=4)
    assert pool.submit(lambda: 1).result(timeout=5) == 1
    # One worker live; spawning the second fails -- submit must
    # still succeed on the live worker, not refuse.
    with _patch_start_failure():
        fut = pool.submit(lambda: 2)
    assert fut.result(timeout=5) == 2
    pool.shutdown()


def test_prewarm_start_failure_not_marked_and_retryable():
    import src.ai.context_compression as cc

    cc._prewarmed = False
    try:
        with mock.patch.object(
                cc.importlib.util, "find_spec", return_value=object()), \
                _patch_start_failure():
            cc.prewarm()  # must not raise
        assert cc._prewarmed is False
        # Absent headroom also leaves the door open.
        with mock.patch.object(
                cc.importlib.util, "find_spec", return_value=None):
            cc.prewarm()
        assert cc._prewarmed is False
    finally:
        cc._prewarmed = False


def test_prewarm_success_marks_once():
    import src.ai.context_compression as cc

    cc._prewarmed = False
    started = []

    class _OkThread(threading.Thread):
        def start(self):
            started.append(1)

    try:
        with mock.patch.object(
                cc.importlib.util, "find_spec", return_value=object()), \
                mock.patch.object(cc.threading, "Thread", _OkThread):
            cc.prewarm()
            cc.prewarm()
        assert cc._prewarmed is True
        assert started == [1]
    finally:
        cc._prewarmed = False


class _Lease:
    def acquire(self, owner, ttl):
        from src.distribution.coordination import FencingToken
        return (True, FencingToken(7))

    def validate(self, owner, token):
        return True

    def renew(self, owner, token, ttl):
        return token

    def release(self, owner, token):
        return True

    def current(self):
        return None


def test_election_renewal_start_failure_no_raise_no_dead_task():
    from src.distribution.election import LeaderElection

    election = LeaderElection(
        lease=_Lease(), lease_duration=60000, renewal_deadline=60000)
    notified = []
    election.add_listener(lambda who, flag: notified.append((who, flag)))
    with _patch_start_failure():
        assert election.start_election("node-1") is True
    assert election._renewal_task is None
    assert notified == [("node-1", True)]
    # Already-leader path heals the missing renewal thread.
    assert election.start_election("node-1") is True
    assert election._renewal_task is not None
    assert election._renewal_task.is_alive()
    assert election.step_down("node-1") is True


def test_election_step_down_restart_failure_keeps_leadership():
    from src.distribution.election import LeaderElection

    class _RefuseRelease(_Lease):
        def release(self, owner, token):
            return False

    election = LeaderElection(
        lease=_RefuseRelease(), lease_duration=60000,
        renewal_deadline=60000)
    assert election.start_election("node-1") is True
    with _patch_start_failure():
        # Release refused -> still leader; renewal restart fails
        # cleanly instead of raising out of step_down.
        assert election.step_down("node-1") is False
    assert election._renewal_task is None
    assert election.is_leader("node-1") is True
    election._stop_renewal()
