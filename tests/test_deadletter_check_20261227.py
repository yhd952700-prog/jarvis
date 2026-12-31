"""deadletter-check: event dead-letter retry/entry residual shapes."""
from __future__ import annotations

from src.kernels._base import KernelLifecycle
from src.kernels.event import DeadLetterEntry, Event, EventBus


def _bus():
    bus = EventBus()
    bus.lifecycle = KernelLifecycle.READY
    calls = {"ok": 0, "bad": 0}

    def ok(event):
        calls["ok"] += 1

    def bad(event):
        calls["bad"] += 1
        raise RuntimeError("boom")

    bus.subscribe("t", ok)
    bus.subscribe("t", bad)
    return bus, calls


def test_resolved_retry_never_redispatches():
    bus, calls = _bus()
    bus.publish(Event("t", "s"))
    entry = bus.get_dead_letters(unresolved_only=False)[0]
    entry.resolved = True
    assert bus.retry_dead_letter(0) is True
    assert calls == {"ok": 1, "bad": 1}


def test_retry_only_failed_handler_not_broadcast():
    bus, calls = _bus()
    bus.publish(Event("t", "s"))
    assert bus.retry_dead_letter(0) is False
    # ok handler already succeeded once; retrying the dead letter
    # must not repeat its side effect.
    assert calls == {"ok": 1, "bad": 2}
    assert len(bus.get_dead_letters(unresolved_only=False)) == 2


def test_retry_at_cap_failure_is_not_fake_success():
    bus, calls = _bus()
    for _ in range(1000):
        bus.publish(Event("t", "s"))
    assert len(bus.get_dead_letters(unresolved_only=False)) == 1000
    assert bus.retry_dead_letter(999) is False
    assert calls["bad"] == 1001
    # The retried entry stays unresolved; no success was fabricated
    # by cap eviction shifting the list under a slice comparison.
    assert bus.get_dead_letters(unresolved_only=False)[-2].resolved is False


def test_evil_int_index_never_hooks():
    bus, calls = _bus()
    bus.publish(Event("t", "s"))

    class EvilInt(int):
        def __le__(self, other):
            raise AssertionError("evil hook")

        def __lt__(self, other):
            raise AssertionError("evil hook")

    assert bus.retry_dead_letter(EvilInt(0)) is False
    assert calls == {"ok": 1, "bad": 1}


def test_tampered_entry_fields_judged_on_read():
    bus, _calls = _bus()
    bus.publish(Event("t", "s"))
    entry = bus.get_dead_letters(unresolved_only=False)[0]
    entry.resolved = "false"
    entry.attempt = {"api_key": "SECRET"}
    entry.subscription_id = {"api_key": "SECRET"}
    entry.error = {"api_key": "SECRET"}
    entry.timestamp = "garbage"
    rows = bus.get_dead_letters()
    assert len(rows) == 1
    assert rows[0].resolved is False
    assert rows[0].attempt == 1
    assert rows[0].subscription_id == ""
    assert isinstance(rows[0].error, RuntimeError)
    assert "SECRET" not in repr(rows[0].error)
    assert rows[0].timestamp is not None
    # No identifiable failed handler: honest refusal, no broadcast.
    assert bus.retry_dead_letter(0) is False


def test_direct_garbage_entry_neutralised():
    entry = DeadLetterEntry(
        {"api_key": "SECRET"}, {"api_key": "SECRET"},
        {"api_key": "SECRET"}, attempt="false")
    assert entry.event is None
    assert isinstance(entry.error, RuntimeError)
    assert entry.subscription_id == ""
    assert entry.attempt == 1
    assert entry.resolved is False


def test_paused_retry_does_not_duplicate_dead_letter():
    bus = EventBus()
    bus.lifecycle = KernelLifecycle.PAUSED
    try:
        bus.publish(Event("t", "s"))
    except Exception:
        pass
    assert len(bus.get_dead_letters(unresolved_only=False)) == 1
    assert bus.retry_dead_letter(0) is False
    rows = bus.get_dead_letters(unresolved_only=False)
    assert len(rows) == 1
    assert rows[0].attempt == 1
    assert rows[0].resolved is False


def test_reminder_dead_letter_cross_user_never_marks_victim():
    from datetime import datetime

    from src.tasks.reminders import ReminderService

    calls = []

    class Store:
        def get(self, reminder_id):
            return {"id": reminder_id, "user_id": "victim",
                    "status": "active", "repeat_kind": "once",
                    "space_id": None}

        def record_delivery(self, **kw):
            calls.append(("delivery", kw))

        def mark_fired(self, *args, **kw):
            calls.append(("fired", args))

        def set_error(self, *args):
            calls.append(("error", args))

    class Scheduler:
        def now(self):
            return datetime(2026, 12, 27)

    svc = object.__new__(ReminderService)
    svc.store = Store()
    svc.scheduler = Scheduler()
    svc.handle_dead_letter({
        "job_name": "jarvis.reminder.fire",
        "payload": {"reminder_id": "r1", "user_id": "attacker"},
        "last_error": "boom",
    })
    assert calls == []
