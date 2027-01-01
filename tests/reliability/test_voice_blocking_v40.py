"""I/J v40: voice async engine-call admission bound.

Sync-helper call-surface deep scan: voice endpoints ran STT/TTS/
voiceprint/diarize/translate sync engines via bare
asyncio.to_thread, so admission was unbounded (probe: 20
concurrent transcribes all admitted, queued in the default
executor pinning up to 25MB audio each, zero refusals; a hung
engine queued every later request behind it forever) and provider
construction ran on the gateway loop.  Engine phases now run via
_run_voice_blocking bounded pool
JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT: full fails fast 503
retryable voice_busy before touching the engine, slot released
only when the worker thread truly ends.
"""
import asyncio
import threading
import time
import types

import pytest
from fastapi import HTTPException

from src.common.engines import EngineUnavailableError
from src.gateway import voice as v


class _Upload:
    filename = "a.webm"

    async def read(self, n=-1):
        return b"x" * 100


def _provider(monkeypatch, fn):
    monkeypatch.setattr(
        v, "get_stt_provider",
        lambda: types.SimpleNamespace(transcribe=fn))


def _result():
    return types.SimpleNamespace(
        text="hi", language="zh", engine="e", model="m")


def test_slow_transcribe_does_not_block_loop(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "8")
    _provider(monkeypatch, lambda *a: (time.sleep(0.6), _result())[1])

    async def main():
        gaps = []
        last = time.monotonic()

        async def hb():
            nonlocal last
            for _ in range(40):
                await asyncio.sleep(0.02)
                now = time.monotonic()
                gaps.append(now - last)
                last = now

        task = asyncio.create_task(hb())
        out = await v.voice_transcribe(file=_Upload(), language="zh")
        await task
        return out, max(gaps)

    out, gap = asyncio.run(main())
    assert out["text"] == "hi"
    assert gap < 0.3


def test_full_pool_fails_fast_busy_engine_untouched(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    calls = []

    def slow(*a):
        calls.append(1)
        started.set()
        release.wait(5)
        return _result()

    _provider(monkeypatch, slow)

    async def main():
        first = asyncio.create_task(
            v.voice_transcribe(file=_Upload(), language="zh"))
        assert await asyncio.to_thread(started.wait, 5)
        t0 = time.monotonic()
        with pytest.raises(HTTPException) as ei:
            await v.voice_transcribe(file=_Upload(), language="zh")
        assert time.monotonic() - t0 < 0.5
        assert ei.value.status_code == 503
        assert ei.value.detail["code"] == "voice_busy"
        assert ei.value.detail["retryable"] is True
        assert len(calls) == 1
        release.set()
        assert (await first)["text"] == "hi"

    asyncio.run(main())


def test_cancel_does_not_free_slot_or_double_run(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    calls = []

    def slow(*a):
        calls.append(1)
        started.set()
        release.wait(5)
        return _result()

    _provider(monkeypatch, slow)

    async def main():
        first = asyncio.create_task(
            v.voice_transcribe(file=_Upload(), language="zh"))
        assert await asyncio.to_thread(started.wait, 5)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        # worker thread still running: slot must stay taken
        with pytest.raises(HTTPException) as ei:
            await v.voice_transcribe(file=_Upload(), language="zh")
        assert ei.value.detail["code"] == "voice_busy"
        release.set()
        for _ in range(100):
            if v._VOICE_BLOCKING_INFLIGHT == 0:
                break
            await asyncio.sleep(0.02)
        assert v._VOICE_BLOCKING_INFLIGHT == 0
        assert len(calls) == 1
        out = await v.voice_transcribe(file=_Upload(), language="zh")
        assert out["text"] == "hi"
        assert len(calls) == 2

    asyncio.run(main())


def test_cap_env_invalid_and_clamped(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "junk")
    assert v._max_voice_blocking_in_flight() == 8
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "0")
    assert v._max_voice_blocking_in_flight() == 1
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "9999")
    assert v._max_voice_blocking_in_flight() == 64
    monkeypatch.delenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT")
    assert v._max_voice_blocking_in_flight() == 8


def test_deep_error_does_not_fold_busy_into_502():
    busy = HTTPException(status_code=503, detail={
        "code": "voice_busy", "retryable": True, "message": "繁忙"})
    assert v._voice_deep_error(busy) is busy


def test_engine_error_mapping_unchanged(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT", "8")

    def unavailable(*a):
        raise EngineUnavailableError("没装", "装它")

    _provider(monkeypatch, unavailable)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(v.voice_transcribe(file=_Upload(), language="zh"))
    assert ei.value.status_code == 503
    assert ei.value.detail["install_hint"] == "装它"

    def bad(*a):
        raise ValueError("坏录音")

    _provider(monkeypatch, bad)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(v.voice_transcribe(file=_Upload(), language="zh"))
    assert ei.value.status_code == 400
