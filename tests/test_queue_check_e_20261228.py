"""queue-check e: bulkhead waiting-queue FIFO/ticket/reset/tamper.

Bulk-check 20261226 left "Bulkhead queue fairness" untouched:
notify_all let any waiter steal the slot (probe order w1,w0,w3,
w2,w4), a fresh caller barged past queued waiters, timeout and
admission popped the head entry regardless of owner, reset()
cleared queue entries leaving invisible waiters past the bound,
and tampered config/active/queue/metrics crashed or over-admitted.
"""
import threading
import time

import pytest

from src.resilience.bulkhead import Bulkhead


def _waiter(bulkhead, name, order, timeout=5.0, hold=0.02):
    def run():
        if bulkhead.acquire(timeout=timeout):
            order.append(name)
            time.sleep(hold)
            bulkhead.release()
    return threading.Thread(target=run)


def test_bulkhead_queue_admits_fifo():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=10,
                        queue_timeout=5.0)
    assert bulkhead.acquire()
    order = []
    threads = []
    for i in range(5):
        thread = _waiter(bulkhead, f"w{i}", order)
        thread.start()
        threads.append(thread)
        time.sleep(0.08)
    bulkhead.release()
    for thread in threads:
        thread.join(2)
    assert order == [f"w{i}" for i in range(5)]


def test_bulkhead_fresh_caller_never_barges_past_queue():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=10,
                        queue_timeout=5.0)
    assert bulkhead.acquire()
    order = []
    head = _waiter(bulkhead, "head", order)
    head.start()
    time.sleep(0.15)
    # Release race window: slot free, head not yet woken.
    with bulkhead._condition:
        bulkhead._active -= 1
    fresh = _waiter(bulkhead, "fresh", order)
    fresh.start()
    time.sleep(0.15)
    assert order == []  # fresh queued behind head, never barged
    with bulkhead._condition:
        bulkhead._condition.notify_all()
    head.join(2)
    fresh.join(2)
    assert order == ["head", "fresh"]


def test_bulkhead_timeout_removes_own_ticket_only():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=2,
                        queue_timeout=5.0)
    assert bulkhead.acquire()
    order = []
    head = _waiter(bulkhead, "head", order)
    head.start()
    time.sleep(0.15)
    head_ticket = list(bulkhead._queue)[0]
    tail = _waiter(bulkhead, "tail", order, timeout=0.3)
    tail.start()
    tail.join(2)
    # Tail timed out: head's ticket is still the queued entry.
    assert list(bulkhead._queue) == [head_ticket]
    assert bulkhead.queue_count == 1
    bulkhead.release()
    head.join(2)
    assert order == ["head"]


def test_bulkhead_reset_rejects_waiters_not_invisible():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=1,
                        queue_timeout=5.0)
    assert bulkhead.acquire()
    results = {}

    def wait(name):
        results[name] = bulkhead.acquire(timeout=5.0)
        if results[name]:
            bulkhead.release()

    waiter = threading.Thread(target=wait, args=("w1",))
    waiter.start()
    time.sleep(0.15)
    bulkhead.reset()
    waiter.join(2)
    assert results == {"w1": False}  # rejected, never invisible
    assert bulkhead.active_count == 1  # holder still holds
    assert bulkhead.queue_count == 0
    bulkhead.release()
    assert bulkhead.acquire(timeout=1.0)
    bulkhead.release()


def test_bulkhead_tampered_internals_fail_closed():
    for mutate in (
            lambda b: setattr(b._config, "max_concurrent", 10 ** 9),
            lambda b: setattr(b._config, "max_concurrent", 0),
            lambda b: setattr(b._config, "max_queue_size", -2),
            lambda b: setattr(b._config, "queue_timeout", float("nan"))):
        bulkhead = Bulkhead(max_concurrent=1, max_queue_size=1,
                            queue_timeout=0.2)
        mutate(bulkhead)
        with pytest.raises(ValueError):
            bulkhead.acquire(timeout=0.2)
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=1,
                        queue_timeout=0.2)
    bulkhead._active = "x"
    bulkhead._queue = None
    bulkhead._metrics = None
    # Garbage active reads full (fail-closed), never crashes.
    assert bulkhead.acquire(timeout=0.2) is False
    assert bulkhead.queue_count == 0
    assert bulkhead.metrics.total_calls >= 1


def test_bulkhead_multi_slot_wakes_heads_in_order():
    bulkhead = Bulkhead(max_concurrent=2, max_queue_size=10,
                        queue_timeout=5.0)
    assert bulkhead.acquire()
    assert bulkhead.acquire()
    order = []
    threads = []
    for i in range(4):
        thread = _waiter(bulkhead, f"w{i}", order, hold=0.1)
        thread.start()
        threads.append(thread)
        time.sleep(0.08)
    bulkhead.release()
    bulkhead.release()
    for thread in threads:
        thread.join(2)
    assert order[:2] == ["w0", "w1"]
    assert order[2:] == ["w2", "w3"]
    assert bulkhead.active_count == 0
    assert bulkhead.queue_count == 0
