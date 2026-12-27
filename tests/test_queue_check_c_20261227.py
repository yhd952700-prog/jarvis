"""queue-check c guards 20261227: routine/reminder queue producer keys.

Job keys are idempotency identities persisted in the queue: container
ids must never repr (secret) into a key/payload, NaN/inf/huge
occurrences must never mint a never-firing key, garbage routine rows
must fail closed instead of crashing the producer, and a tampered
scheduler return must never read as a real job id. Valid inputs keep
byte-identical keys.
"""
import math

from src.tasks.reminders import (
    reminder_dispatch_key, reminder_job_key, reminder_key_prefix)
from src.tasks.routines import (
    TRIGGER_SCHEDULE, enqueue_routine_fire, routine_fire_job_key,
    routine_queue_space_id)

SECRET = {"secret": "sk-LEAK"}


class _FakeScheduler:
    def __init__(self, ret=7):
        self.ret = ret
        self.calls = []

    def enqueue(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.ret


def _routine(**over):
    base = {"trigger_type": TRIGGER_SCHEDULE, "routine_id": "r1",
            "next_run_at": 1700000000}
    base.update(over)
    return base


def test_valid_keys_byte_identical():
    assert routine_fire_job_key("r1", 1700000000) == \
        "jarvis.routine.fire:r1:1700000000"
    assert reminder_job_key("r1", 2, "2026-01-01T09:00:00+00:00") == \
        "reminder:r1:v2:2026-01-01T09:00:00+00:00"
    assert reminder_key_prefix("r1") == "reminder:r1:"
    assert reminder_dispatch_key("r1", 2, "occ") == \
        "reminder:r1:v2:occ:dispatch"
    fake = _FakeScheduler()
    assert enqueue_routine_fire(fake, _routine()) == 7
    assert fake.calls[0][1]["job_key"] == \
        "jarvis.routine.fire:r1:1700000000"
    assert fake.calls[0][1]["payload"] == {
        "routine_id": "r1", "occurrence": 1700000000.0}


def test_routine_key_garbage_never_mints_identity():
    for bad_id in (SECRET, ["r1"], None, "", "   ", 123):
        key = routine_fire_job_key(bad_id, 1700000000)
        assert "sk-LEAK" not in key and "{" not in key
    for bad_occ in (SECRET, float("nan"), float("inf"), True, 10 ** 30,
                    "1700000000", None):
        key = routine_fire_job_key("r1", bad_occ)
        assert "nan" not in key and "inf" not in key
        assert "sk-LEAK" not in key


def test_reminder_key_garbage_never_mints_identity():
    for args in ((SECRET, 1, "occ"), ("r1", SECRET, "occ"),
                 ("r1", True, "occ"), ("r1", 1, SECRET),
                 ("r1", 10 ** 30, "occ"), ("r1", -1, "occ"),
                 ("r1", 1, "x" * 100000)):
        key = reminder_job_key(*args)
        assert "sk-LEAK" not in key and "{" not in key
        assert len(key) < 512
    assert "sk-LEAK" not in reminder_key_prefix(SECRET)
    assert "sk-LEAK" not in reminder_dispatch_key(SECRET, SECRET, SECRET)


def test_routine_queue_space_id_fail_closed():
    assert routine_queue_space_id("x") is None
    assert routine_queue_space_id(None) is None
    assert routine_queue_space_id({"space_id": SECRET}) is None
    assert routine_queue_space_id({"agent_bot": SECRET}) is None
    assert routine_queue_space_id({"space_id": "s" * 100000}) is None
    assert routine_queue_space_id({"space_id": " sp1 "}) == "sp1"


def test_enqueue_routine_fire_garbage_rows_fail_closed():
    fake = _FakeScheduler()
    assert enqueue_routine_fire(fake, "x") is None
    assert enqueue_routine_fire(fake, _routine(routine_id=SECRET)) is None
    assert enqueue_routine_fire(
        fake, {k: v for k, v in _routine().items()
               if k != "routine_id"}) is None
    assert fake.calls == []
    # Container space never rides into the queue as a repr identity;
    # the job still enqueues globally.
    fake2 = _FakeScheduler()
    assert enqueue_routine_fire(
        fake2, _routine(space_id=SECRET)) == 7
    assert "space_id" not in fake2.calls[0][1]


def test_enqueue_routine_fire_tampered_return_not_a_job_id():
    for bad_ret in (True, 10 ** 30, 3.9, "7", SECRET, None, -1, 0,
                    math.nan):
        fake = _FakeScheduler(ret=bad_ret)
        assert enqueue_routine_fire(fake, _routine()) is None
