import pytest
from src.kernels.event import EventBus
from src.kernels.event.signal_envelope import (
    MAX_PAYLOAD_BYTES, SignalRejected, ingest_signal, reconnect_backoff_ms,
    validate_envelope)


def _bus():
    bus = EventBus()
    from src.kernels._base import KernelLifecycle
    bus.lifecycle = KernelLifecycle.READY
    return bus


def test_ingest_publishes_on_kernel_bus():
    bus = _bus(); seen = []
    bus.subscribe("task.done", seen.append)
    ingest_signal(bus, {"topic": "task.done", "source": "sidecar",
                        "payload": {"task_id": "t1"}},
                  expected_space_id="s1")
    assert len(seen) == 1 and seen[0].space_id == "s1"


def test_payload_cap_and_topic_shape():
    with pytest.raises(SignalRejected):
        validate_envelope({"topic": "task.done", "source": "x",
                           "payload": {"blob": "a" * (MAX_PAYLOAD_BYTES + 1)}})
    for bad in ("Task.Done", "nodot", "task..done", ""):
        with pytest.raises(SignalRejected):
            validate_envelope({"topic": bad, "source": "x", "payload": {}})


def test_approval_topic_and_space_mismatch_rejected():
    bus = _bus()
    with pytest.raises(SignalRejected):
        ingest_signal(bus, {"topic": "approval.granted", "source": "x",
                            "payload": {}})
    with pytest.raises(SignalRejected):
        ingest_signal(bus, {"topic": "task.done", "source": "x",
                            "payload": {"space_id": "other"}},
                      expected_space_id="s1")


def test_backoff_bounds():
    assert reconnect_backoff_ms(0, jitter=1.0) == 500
    assert reconnect_backoff_ms(99, jitter=1.0) == 30000
    assert reconnect_backoff_ms(3, jitter=0.0) == 0
    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(-1)
