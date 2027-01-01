"""I/J v47: SSE stream admission bound + unstarted-stream cleanup.

Event/signal/avatar SSE faces subscribed per connection with no
admission bound (each stream pins a bus/engine subscription plus a
bounded queue; publish fan-out walks every subscriber), and the
subscription was released only in the response generator's
``finally`` -- a disconnect before the first frame left the
generator unstarted and leaked the subscription forever (probe:
20 streams opened and closed unstarted, bus subscriptions stayed
20).  Now all three faces share ``acquire_stream_lease``
(JARVIS_MAX_SSE_STREAMS default 64 clamped [1,1024], invalid falls
back); full fails fast 503 retryable before subscribing, and
``ManagedStream.aclose()`` runs cleanup whether or not the
generator ever started.
"""
import asyncio
import types

import pytest
from fastapi import HTTPException

from src.common import stream_admission as sa


def _payload():
    return types.SimpleNamespace(sub="probe", metadata={"scope": "L0"})


def _request():
    return types.SimpleNamespace(headers={})


def test_lease_cap_idempotent_and_env(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "2")
    a = sa.acquire_stream_lease()
    b = sa.acquire_stream_lease()
    try:
        assert sa.active_streams() == 2
        with pytest.raises(sa.StreamAdmissionBusy):
            sa.acquire_stream_lease()
    finally:
        a.release()
        a.release()  # idempotent: second release frees nothing
        assert sa.active_streams() == 1
        b.release()
    assert sa.active_streams() == 0
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "garbage")
    assert sa._max_streams() == 64
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "99999")
    assert sa._max_streams() == 1024
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "0")
    assert sa._max_streams() == 1


def test_event_stream_cap_and_unstarted_close_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "2")
    from src.gateway.events import stream_events
    from src.kernels.event import get_event_bus

    async def main():
        bus = get_event_bus()
        before = len(bus.get_subscriptions("*"))
        resps = [await stream_events(_request(), space_id=None,
                                     since=None, payload=_payload())
                 for _ in range(2)]
        assert len(bus.get_subscriptions("*")) == before + 2
        with pytest.raises(HTTPException) as exc:
            await stream_events(_request(), space_id=None, since=None,
                                payload=_payload())
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "event_stream_busy"
        assert exc.value.detail["retryable"] is True
        # Full pool subscribed nothing extra.
        assert len(bus.get_subscriptions("*")) == before + 2
        # Close before first frame: subscription + lease released,
        # not leaked (the pre-fix probe stayed at +20).
        for resp in resps:
            await resp.body_iterator.aclose()
        assert len(bus.get_subscriptions("*")) == before
        assert sa.active_streams() == 0
        again = await stream_events(_request(), space_id=None,
                                    since=None, payload=_payload())
        await again.body_iterator.aclose()
        assert sa.active_streams() == 0

    asyncio.run(main())


def test_signals_share_pool_and_started_close_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")
    monkeypatch.setenv("JARVIS_EVENT_STREAM_HEARTBEAT_MS", "50")
    from src.gateway.events import stream_events, stream_signals
    from src.kernels.event import get_event_bus

    async def main():
        bus = get_event_bus()
        before = len(bus.get_subscriptions("*"))
        held = await stream_events(_request(), space_id=None,
                                   since=None, payload=_payload())
        with pytest.raises(HTTPException) as exc:
            await stream_signals(_request(), space_id=None,
                                 payload=_payload())
        assert exc.value.status_code == 503
        await held.body_iterator.aclose()
        assert sa.active_streams() == 0
        resp = await stream_signals(_request(), space_id=None,
                                    payload=_payload())
        first = await resp.body_iterator.__anext__()
        assert "catchup" in str(first.data)
        await resp.body_iterator.aclose()
        assert len(bus.get_subscriptions("*")) == before
        assert sa.active_streams() == 0

    asyncio.run(main())


def test_avatar_stream_cap_and_unstarted_close_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")
    from src.api import avatar_state_api as av

    unsubscribed = []
    monkeypatch.setattr(av, "_stream_context", lambda req: object())
    monkeypatch.setattr(av, "ensure_adapters_attached", lambda: None)
    monkeypatch.setattr(av, "_snapshot_payload", lambda ctx: {
        "seq": 0, "employees": [], "jarvis": {"chief_bot_id": None}})
    monkeypatch.setattr(av, "get_avatar_engine", lambda: types.SimpleNamespace(
        subscribe=lambda cb: (lambda: unsubscribed.append(1))))

    async def main():
        resp = av.stream_avatar_state(_request(), since_seq=None)
        assert len(av._listeners) == 1
        with pytest.raises(HTTPException) as exc:
            av.stream_avatar_state(_request(), since_seq=None)
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "avatar_stream_busy"
        assert len(av._listeners) == 1  # busy subscribed nothing
        await resp.body_iterator.aclose()
        assert unsubscribed == [1]
        assert len(av._listeners) == 0
        assert sa.active_streams() == 0

    asyncio.run(main())


def test_managed_stream_cleanup_once_on_error_and_close():
    cleaned = []

    async def boom():
        yield 1
        raise RuntimeError("boom")

    async def main():
        stream = sa.ManagedStream(boom(), lambda: cleaned.append(1))
        assert await stream.__anext__() == 1
        with pytest.raises(RuntimeError):
            await stream.__anext__()
        await stream.aclose()
        assert cleaned == [1]

    asyncio.run(main())
