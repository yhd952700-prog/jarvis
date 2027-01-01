"""I/J v48: desktop screen SSE + chat stream admission bound.

v47 bounded event/signal/avatar SSE, but the desktop screen
streams and the chat stream still admitted unbounded concurrency:
each desktop stream pins a frame generator for up to 600 frames
contending the bounded capture pool (probe: cap 2 still admitted
5 streams, zero leases, first-frame capture ran for every one),
and each chat stream pins a producer thread, a 64-frame queue,
the session turn lock and a live model generation -- with the
producer thread running on to close out after a disconnect, so
releasing a lease at disconnect would let abandoned producers
accumulate past the cap.

Now both faces share the v47 lease pool
(JARVIS_MAX_SSE_STREAMS): full fails fast 503 retryable before
capture / dedup / model work, setup failure releases the lease,
an unstarted stream releases on close, and the chat lease is held
until the producer thread truly ends.
"""
import asyncio
import contextlib
import threading
import types

import pytest
from fastapi import HTTPException

from src.common import stream_admission as sa

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000a49444154789c6360000000020001e221bc33000000"
    "0049454e44ae426082")


async def _wait_active(expected):
    # Chat lease releases when the producer thread truly ends,
    # which may land just after the consumer sees the end frame.
    for _ in range(100):
        if sa.active_streams() == expected:
            return
        await asyncio.sleep(0.02)
    assert sa.active_streams() == expected


def _desktop_endpoint(service, suffix):
    from src.gateway.desktop_control import build_router

    router = build_router(service=service)
    for route in router.routes:
        if getattr(route, "path", "").endswith(suffix):
            return route.endpoint
    raise AssertionError(suffix)


def test_desktop_screen_cap_busy_before_capture_and_unstarted_release(
        monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "2")
    calls = {"n": 0}

    class Svc:
        def screen_frame(self, session_id):
            calls["n"] += 1
            return {"available": True, "media_type": "image/png",
                    "data": PNG_1PX}

    fn = _desktop_endpoint(Svc(), "/sessions/{session_id}/screen/stream")

    async def main():
        resps = [fn("s1", interval_ms=1000, max_frames=60, viewer=None)
                 for _ in range(2)]
        assert sa.active_streams() == 2
        assert calls["n"] == 2
        with pytest.raises(HTTPException) as exc:
            fn("s1", interval_ms=1000, max_frames=60, viewer=None)
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "desktop_stream_busy"
        assert exc.value.detail["retryable"] is True
        # Busy touched no capture.
        assert calls["n"] == 2
        # Close before first frame releases, not leaks.
        for resp in resps:
            await resp.body_iterator.aclose()
        assert sa.active_streams() == 0
        again = fn("s1", interval_ms=1000, max_frames=1, viewer=None)
        frames = [frame async for frame in again.body_iterator]
        assert frames
        assert frames[0]["event"] == "frame"
        assert sa.active_streams() == 0

    asyncio.run(main())


def test_desktop_unavailable_and_bot_browser_share_pool(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")

    class Unavailable:
        def screen_frame(self, session_id):
            return {"available": False, "reason": "no screen"}

    fn = _desktop_endpoint(
        Unavailable(), "/sessions/{session_id}/screen/stream")
    with pytest.raises(HTTPException) as exc:
        fn("s1", interval_ms=1000, max_frames=60, viewer=None)
    assert exc.value.status_code == 409
    # 409 setup failure released the lease.
    assert sa.active_streams() == 0

    touched = {"n": 0}

    def fake_get_bot_session(bot_key, space_id=""):
        touched["n"] += 1
        return types.SimpleNamespace(
            screenshot_png=lambda: PNG_1PX)

    import src.ai.tools.browser_tools as browser_tools
    monkeypatch.setattr(
        browser_tools, "get_bot_session", fake_get_bot_session)
    bot_fn = _desktop_endpoint(
        Unavailable(), "/bots/{bot_key}/browser/screen/stream")

    async def main():
        held = sa.acquire_stream_lease()
        try:
            with pytest.raises(HTTPException) as busy:
                bot_fn("bot-1", space_id="", interval_ms=1000,
                       max_frames=60, viewer=None)
            assert busy.value.status_code == 503
            assert busy.value.detail["code"] == "desktop_stream_busy"
            assert touched["n"] == 0  # busy before screenshot
        finally:
            held.release()
        resp = bot_fn("bot-1", space_id="", interval_ms=1000,
                      max_frames=1, viewer=None)
        assert sa.active_streams() == 1
        await resp.body_iterator.aclose()  # unstarted close
        assert sa.active_streams() == 0

    asyncio.run(main())


class _FakeAssistant:
    def __init__(self, release_producer=None):
        self.turn = 1
        self.provider = types.SimpleNamespace(
            model="fake", last_fell_back_from=None)
        self.last_turn_status = "completed"
        self.last_turn_error = None
        self.last_turn_reason = None
        self.last_turn_technical_detail = None
        self.last_turn_correlation_id = "corr-1"
        self.bot_row = None
        self.release_producer = release_producer
        self.producer_finished = threading.Event()

    @contextlib.contextmanager
    def serialized_turn(self, cancel_token=None):
        yield

    def chat_stream(self, message, **kwargs):
        try:
            yield "hi"
            if self.release_producer is not None:
                self.release_producer.wait(timeout=5)
                yield "bye"
        finally:
            self.producer_finished.set()


def _patch_chat(monkeypatch, assistant, calls):
    from src.gateway import chat

    monkeypatch.setattr(chat, "_assert_chat_space", lambda *a, **k: None)
    monkeypatch.setattr(
        chat, "_assert_session_active", lambda *a, **k: None)
    monkeypatch.setattr(
        chat, "_enforce_takeover_dispatch_block", lambda req: None)
    monkeypatch.setattr(
        chat, "_enforce_usage_caps", lambda req, principal: None)
    monkeypatch.setattr(
        chat, "_validated_attachments", lambda req, principal: [])
    monkeypatch.setattr(
        chat, "_route_decision", lambda req, principal: ("standard", False))

    def assistant_for(req, principal, space_id=None):
        calls["assistant_for"] += 1
        return assistant

    monkeypatch.setattr(chat, "_assistant_for", assistant_for)
    monkeypatch.setattr(
        chat, "build_knowledge_context",
        lambda *a, **k: {"sources": []})
    monkeypatch.setattr(
        chat, "_distill_fewshot_block", lambda *a, **k: None)
    monkeypatch.setattr(
        chat, "knowledge_prompt",
        lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(
        chat, "_fewshot_prompt",
        lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(
        chat, "_bot_prompt", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(
        chat, "_mark_served_model_verified", lambda *a, **k: None)
    return chat


def _chat_req(chat, session_id="s1"):
    return chat.ChatRequest(message="hello", session_id=session_id)


def test_chat_stream_cap_busy_before_model_and_unstarted_release(
        monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")
    calls = {"assistant_for": 0}
    chat = _patch_chat(monkeypatch, _FakeAssistant(), calls)

    async def main():
        first = chat.chat_stream(
            _chat_req(chat), principal="root",
            idempotency_key=None, space_id=None)
        assert sa.active_streams() == 1
        assert calls["assistant_for"] == 1
        with pytest.raises(HTTPException) as exc:
            chat.chat_stream(
                _chat_req(chat, "s-cap-2"), principal="root",
                idempotency_key=None, space_id=None)
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "chat_stream_busy"
        assert exc.value.detail["retryable"] is True
        # Busy consumed no dedup claim and touched no model setup.
        assert calls["assistant_for"] == 1
        # Unstarted close releases instead of leaking.
        await first.body_iterator.aclose()
        assert sa.active_streams() == 0
        again = chat.chat_stream(
            _chat_req(chat), principal="root",
            idempotency_key=None, space_id=None)
        frames = [frame async for frame in again.body_iterator]
        assert any("done" in str(frame) for frame in frames)
        await _wait_active(0)

    asyncio.run(main())


def test_chat_disconnect_holds_lease_until_producer_ends(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")
    release = threading.Event()
    assistant = _FakeAssistant(release_producer=release)
    calls = {"assistant_for": 0}
    chat = _patch_chat(monkeypatch, assistant, calls)

    async def main():
        resp = chat.chat_stream(
            _chat_req(chat, "s-disconnect"), principal="root",
            idempotency_key=None, space_id=None)
        first = await resp.body_iterator.__anext__()
        assert "hi" in str(first)
        # Disconnect while producer still pinned closing out:
        # lease must stay held, not free the slot early.
        await resp.body_iterator.aclose()
        assert sa.active_streams() == 1
        release.set()
        assert await asyncio.to_thread(
            assistant.producer_finished.wait, 5)
        await _wait_active(0)

    asyncio.run(main())


def test_chat_setup_failure_and_cached_replay_release(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "1")
    calls = {"assistant_for": 0}
    chat = _patch_chat(monkeypatch, _FakeAssistant(), calls)

    def capped(req, principal):
        raise HTTPException(
            status_code=429, detail={"code": "usage_cap_reached"})

    monkeypatch.setattr(chat, "_enforce_usage_caps", capped)
    with pytest.raises(HTTPException) as exc:
        chat.chat_stream(
            _chat_req(chat, "s-setup"), principal="root",
            idempotency_key=None, space_id=None)
    assert exc.value.status_code == 429
    assert sa.active_streams() == 0

    monkeypatch.setattr(
        chat, "_enforce_usage_caps", lambda req, principal: None)
    monkeypatch.setattr(
        chat, "_dedup_claim",
        lambda key, ttl: (None, {"reply": "cached", "status": "completed",
                                 "turn": 3, "correlation_id": "c",
                                 "knowledge": {}, "structured": {}}))

    async def main():
        resp = chat.chat_stream(
            _chat_req(chat, "s-setup"), principal="root",
            idempotency_key="k1", space_id=None)
        assert sa.active_streams() == 1
        frames = [frame async for frame in resp.body_iterator]
        assert any("deduplicated" in str(frame) for frame in frames)
        assert sa.active_streams() == 0

    asyncio.run(main())


def test_deferred_lease_release_transitions(monkeypatch):
    monkeypatch.setenv("JARVIS_MAX_SSE_STREAMS", "4")

    # Never started: cleanup releases immediately and runs the
    # never-started hook exactly once (dedup claim fail).
    never = []
    guard = sa.DeferredLeaseRelease(
        sa.acquire_stream_lease(),
        on_never_started=lambda: never.append(1))
    guard.cleanup()
    assert sa.active_streams() == 0
    assert never == [1]
    guard.worker_done()
    guard.cleanup()
    assert sa.active_streams() == 0
    assert never == [1]

    # Started: cleanup defers until worker truly ends.
    guard = sa.DeferredLeaseRelease(sa.acquire_stream_lease())
    guard.worker_started()
    guard.cleanup()
    assert sa.active_streams() == 1
    guard.worker_done()
    assert sa.active_streams() == 0
    guard.worker_done()
    assert sa.active_streams() == 0

    # Worker ends first: cleanup releases.
    guard = sa.DeferredLeaseRelease(sa.acquire_stream_lease())
    guard.worker_started()
    guard.worker_done()
    assert sa.active_streams() == 1
    guard.cleanup()
    assert sa.active_streams() == 0
