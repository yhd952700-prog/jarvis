"""envelope-check-b: signal/channel envelope residual shapes.

Probe-proven 2026-12-28: evil dict/str hooks crashed or forged
priority, shadow duplicate/attribution keys rode beside the host
identity, plain/split secret + secret keys + bidi rode the payload
onto the bus, unknown top-level fields were a silent second
payload, giant backoff numbers crashed OverflowError, channel
metadata secret markers were a weak local copy (shadow/auth/
bearer/csrf/jwt keys and secret values rode, evil mapping hooks
crashed, unbounded), delivery status evil-eq could confirm.
"""
import pytest

from src.integrations.openclaw.channel_envelope import ChannelRouter
from src.kernels.event import EventBus
from src.kernels.event.signal_envelope import (
    SignalRejected, ingest_signal, reconnect_backoff_ms,
    validate_envelope)


class EvilDict(dict):
    def get(self, k, d=None):
        raise AssertionError("hook-get")

    def items(self):
        raise AssertionError("hook-items")


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("normal")


class EvilMap(dict):
    def __iter__(self):
        raise AssertionError("hook-iter")


BASE = {"topic": "task.done", "source": "sidecar", "payload": {}}


def _bus():
    from src.kernels._base import KernelLifecycle
    bus = EventBus()
    bus.lifecycle = KernelLifecycle.READY
    return bus


def test_signal_evil_hooks_and_unknown_fields_rejected():
    with pytest.raises(SignalRejected):
        validate_envelope(EvilDict(BASE))
    with pytest.raises(SignalRejected):
        validate_envelope({**BASE, "payload": EvilDict(a=1)})
    with pytest.raises(SignalRejected):
        validate_envelope({**BASE, "priority": EvilStr("critical")})
    # Unknown top-level fields are a silent second payload.
    with pytest.raises(SignalRejected):
        validate_envelope({**BASE, "space_id": "other"})
    with pytest.raises(SignalRejected):
        validate_envelope({**BASE, "agent_id": "mallory"})
    # Shadow priority spelling reads the true word, garbage rejects.
    env = validate_envelope({**BASE, "priority": "ｃｒｉｔｉｃａｌ"})
    assert env["priority"] == "critical"
    with pytest.raises(SignalRejected):
        validate_envelope({**BASE, "priority": "urgent"})


def test_signal_payload_secret_shadow_bidi_rejected_copy_judged():
    secret = "sk-" + "a" * 30
    for payload in (
            {"note": secret},
            {"note": "s,k-" + "a" * 30},
            {"api_key": "hunter2"},
            {"ｔｏｋｅｎ": "x"},
            {"note": "x\u202ey"},
            {"a": 1, "ａ": 2},
            {"x": {1: "a"}},
            {"x": 10 ** 30},
    ):
        with pytest.raises(SignalRejected):
            validate_envelope({**BASE, "payload": payload})
    # Judged copy: -0.0 canonical, tuple reads list, no aliasing,
    # ordinary prose / emoji keep.
    src = {"x": -0.0, "items": (1, 2), "note": "100% coverage 👩\u200d💻",
           "nested": {"n": 1}}
    env = validate_envelope({**BASE, "payload": src})
    assert str(env["payload"]["x"]) == "0.0"
    assert env["payload"]["items"] == [1, 2]
    src["nested"]["n"] = 999
    assert env["payload"]["nested"]["n"] == 1


def test_signal_shadow_attribution_never_rides_beside_host():
    for key in ("ｓｐａｃｅ＿ｉｄ", "spaceId", " space_id ", "SPACE_ID",
                "companyId", "agentId", "taskId"):
        bus = _bus()
        seen = []
        bus.subscribe("task.done", seen.append)
        with pytest.raises(SignalRejected):
            ingest_signal(
                bus, {"topic": "task.done", "source": "x",
                      "payload": {key: "other"}},
                expected_space_id="s1")
        assert seen == []
    # Exact attribution keys keep the existing strip/host-wins face.
    bus = _bus()
    seen = []
    bus.subscribe("task.done", seen.append)
    ingest_signal(bus, {"topic": "task.done", "source": "x",
                        "payload": {"task_id": "t1", "space_id": "s1"}},
                  expected_space_id="s1")
    assert seen[0].space_id == "s1"
    assert "task_id" not in seen[0].data


def test_reconnect_backoff_giant_and_evil_never_crash():
    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(1, base_ms=10 ** 400, jitter=1.0)
    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(1, jitter=10 ** 400)

    class EvilInt(int):
        def __lt__(self, other):
            raise AssertionError("hook")

    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(EvilInt(1), jitter=1.0)
    assert reconnect_backoff_ms(0, jitter=1.0) == 500
    assert reconnect_backoff_ms(99, jitter=1.0) == 30000


def _router():
    router = ChannelRouter()
    router.bind_route(channel_id="tg", channel_account_id="a1",
                      external_sender_key="u1", employee_id="e1",
                      session_id="s1")
    return router


def test_channel_metadata_secret_shapes_rejected():
    router = _router()
    secret = "sk-" + "a" * 30
    bad = (EvilMap(a=1), {"ｔｏｋｅｎ": "x"}, {"auth": "x"},
           {"bearer": "x"}, {"csrf": "x"}, {"jwt": "x"},
           {"note": secret}, {"note": "s,k-" + "a" * 30},
           {f"k{i}": i for i in range(1000)})
    for i, meta in enumerate(bad):
        with pytest.raises(ValueError):
            router.normalize_inbound(
                channel_id="tg", channel_account_id="a1",
                external_message_id=f"m{i}", external_sender_key="u1",
                text="hi", metadata=meta)
    ok = router.normalize_inbound(
        channel_id="tg", channel_account_id="a1",
        external_message_id="mok", external_sender_key="u1",
        text="hi", metadata={"note": "100% coverage", "author": "amy"})
    assert ok.duplicate is False


def test_delivery_status_evil_never_confirms_shadow_canonical():
    router = _router()
    assert router.record_delivery("req1", "submitted") == "submitted"
    with pytest.raises(ValueError):
        router.record_delivery("req1", EvilStr("whatever"))
    assert router.delivery_status("req1") == "submitted"
    # Shadow spelling reads the true state word.
    assert router.record_delivery("req1", "ｃｏｎｆｉｒｍｅｄ") \
        == "confirmed"
    assert router.delivery_status("req1") == "confirmed"
