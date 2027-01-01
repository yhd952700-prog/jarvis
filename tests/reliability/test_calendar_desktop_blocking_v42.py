"""I/J v42: calendar_ledger/desktop bare to_thread admission bound.

Calendar async faces ran sync ics import (DB write, up to 5MB),
CalDAV network sync and invoice parse IPC, and desktop SSE ran
sync screenshot fetch, all via bare asyncio.to_thread: admission
was unbounded (probe: 20 concurrent ics imports all admitted,
queued in the default executor, zero refusals; a hung CalDAV
server or capture queued every later request behind it forever).
Calendar phases now share _run_calendar_blocking bounded pool
JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT, desktop frames
_run_desktop_blocking JARVIS_DESKTOP_MAX_BLOCKING_IN_FLIGHT, and
expense OCR shares the v41 engine pool so the same CPU engine is
not double-capped.  Full fails fast 503 retryable per-face busy
code before touching disk/network/capture, slot released only
when the worker thread truly ends.
"""
import asyncio
import threading
import time
import types

import pytest
from fastapi import HTTPException

from src.common.engines import EngineUnavailableError
from src.gateway import calendar_ledger as cl
from src.gateway import desktop_control as dc
from src.gateway import engine_blocking as eb


class _Upload:
    filename = "a.ics"

    async def read(self, n=-1):
        return b"x" * 100


_CTX = types.SimpleNamespace(principal="p1")
_BODY = types.SimpleNamespace(
    url="https://caldav.example", username="u", password="pw")


def _drain():
    async def wait():
        for _ in range(200):
            if (cl._CALENDAR_BLOCKING_INFLIGHT == 0
                    and dc._DESKTOP_BLOCKING_INFLIGHT == 0
                    and eb._ENGINE_BLOCKING_INFLIGHT == 0):
                return
            await asyncio.sleep(0.02)
        raise AssertionError("pools did not drain")

    asyncio.run(wait())


def _fake_store(monkeypatch, fn):
    monkeypatch.setattr(
        cl, "_calendar_store",
        lambda: types.SimpleNamespace(import_ics=fn))


def test_twenty_concurrent_import_admit_cap_refuse_rest(monkeypatch):
    monkeypatch.setenv("JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT", "8")
    release = threading.Event()
    calls = []

    def slow_import(data, src, principal):
        calls.append(1)
        release.wait(5)
        return 3

    _fake_store(monkeypatch, slow_import)

    async def main():
        tasks = [asyncio.create_task(
            cl.import_ics(file=_Upload(), context=_CTX))
            for _ in range(20)]
        await asyncio.sleep(0.5)
        refused = [t for t in tasks if t.done()]
        assert len(refused) == 12
        for t in refused:
            with pytest.raises(HTTPException) as ei:
                await t
            assert ei.value.status_code == 503
            assert ei.value.detail["code"] == "calendar_import_busy"
            assert ei.value.detail["retryable"] is True
        release.set()
        out = await asyncio.gather(
            *[t for t in tasks if t not in refused])
        assert out == [{"imported": 3}] * 8
        assert len(calls) == 8

    asyncio.run(main())
    _drain()


def test_full_calendar_pool_shared_faces_fail_fast(monkeypatch):
    monkeypatch.setenv("JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    touched = []

    def slow_import(data, src, principal):
        touched.append("import")
        started.set()
        release.wait(5)
        return 1

    _fake_store(monkeypatch, slow_import)
    monkeypatch.setattr(
        cl, "sync_caldav",
        lambda *a: touched.append("caldav") or 1)
    monkeypatch.setattr(
        cl, "parse_invoice_text",
        lambda text: touched.append("parse"))

    async def main():
        first = asyncio.create_task(
            cl.import_ics(file=_Upload(), context=_CTX))
        assert await asyncio.to_thread(started.wait, 5)
        attempts = [
            (cl.caldav_sync(body=_BODY, context=_CTX),
             "caldav_sync_busy"),
            (cl._run_calendar_blocking(
                "ledger_parse_busy", "busy",
                cl.parse_invoice_text, "text"),
             "ledger_parse_busy"),
        ]
        for coro, code in attempts:
            t0 = time.monotonic()
            with pytest.raises(HTTPException) as ei:
                await coro
            assert time.monotonic() - t0 < 0.5
            # busy 503 must not fold into caldav 502 mapping
            assert ei.value.status_code == 503
            assert ei.value.detail["code"] == code
            assert ei.value.detail["retryable"] is True
        assert touched == ["import"]
        release.set()
        assert (await first) == {"imported": 1}

    asyncio.run(main())
    _drain()


def test_cancel_does_not_free_slot_or_double_import(monkeypatch):
    monkeypatch.setenv("JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    calls = []

    def slow_import(data, src, principal):
        calls.append(1)
        started.set()
        release.wait(5)
        return 1

    _fake_store(monkeypatch, slow_import)

    async def main():
        first = asyncio.create_task(
            cl.import_ics(file=_Upload(), context=_CTX))
        assert await asyncio.to_thread(started.wait, 5)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        with pytest.raises(HTTPException) as ei:
            await cl.import_ics(file=_Upload(), context=_CTX)
        assert ei.value.detail["code"] == "calendar_import_busy"
        release.set()
        for _ in range(100):
            if cl._CALENDAR_BLOCKING_INFLIGHT == 0:
                break
            await asyncio.sleep(0.02)
        assert cl._CALENDAR_BLOCKING_INFLIGHT == 0
        assert len(calls) == 1
        assert await cl.import_ics(
            file=_Upload(), context=_CTX) == {"imported": 1}
        assert len(calls) == 2

    asyncio.run(main())
    _drain()


def test_expense_ocr_shares_engine_pool_parse_bounded(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "1")
    monkeypatch.setenv("JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT", "8")
    started = threading.Event()
    release = threading.Event()
    touched = []

    def slow_engine():
        started.set()
        release.wait(5)

    monkeypatch.setattr(
        cl, "ocr_image_bytes",
        lambda *a: touched.append("ocr"))

    async def main():
        first = asyncio.create_task(eb.run_engine_blocking(
            "ocr_busy", "busy", slow_engine))
        assert await asyncio.to_thread(started.wait, 5)
        with pytest.raises(HTTPException) as ei:
            await cl.expense_from_image(file=_Upload(), context=_CTX)
        assert ei.value.status_code == 503
        assert ei.value.detail["code"] == "ocr_busy"
        assert touched == []
        release.set()
        await first

    asyncio.run(main())
    _drain()


def test_desktop_frame_pool_full_fails_fast(monkeypatch):
    monkeypatch.setenv("JARVIS_DESKTOP_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    calls = []

    def slow_fetch():
        calls.append(1)
        started.set()
        release.wait(5)
        return ("image/png", b"x", "sha")

    async def main():
        first = asyncio.create_task(dc._run_desktop_blocking(slow_fetch))
        assert await asyncio.to_thread(started.wait, 5)
        t0 = time.monotonic()
        with pytest.raises(HTTPException) as ei:
            await dc._run_desktop_blocking(slow_fetch)
        assert time.monotonic() - t0 < 0.5
        assert ei.value.status_code == 503
        assert ei.value.detail["code"] == "desktop_frame_busy"
        assert ei.value.detail["retryable"] is True
        assert len(calls) == 1
        # cancel does not free the slot early
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        with pytest.raises(HTTPException):
            await dc._run_desktop_blocking(slow_fetch)
        release.set()
        for _ in range(100):
            if dc._DESKTOP_BLOCKING_INFLIGHT == 0:
                break
            await asyncio.sleep(0.02)
        assert dc._DESKTOP_BLOCKING_INFLIGHT == 0
        assert len(calls) == 1

    asyncio.run(main())
    _drain()
    # SSE stream really routes through the bounded pool and ends
    # honestly with the busy reason, no bare to_thread left.
    import inspect
    src = inspect.getsource(dc)
    assert "await _run_desktop_blocking(fetch)" in src
    assert "await asyncio.to_thread" not in src
    assert "desktop_frame_busy" in src


def test_cap_env_and_error_mapping_unchanged(monkeypatch):
    for env, fn in (
            ("JARVIS_CALENDAR_MAX_BLOCKING_IN_FLIGHT",
             cl._max_calendar_blocking_in_flight),
            ("JARVIS_DESKTOP_MAX_BLOCKING_IN_FLIGHT",
             dc._max_desktop_blocking_in_flight)):
        monkeypatch.setenv(env, "junk")
        assert fn() == 8
        monkeypatch.setenv(env, "0")
        assert fn() == 1
        monkeypatch.setenv(env, "9999")
        assert fn() == 64
        monkeypatch.delenv(env)
        assert fn() == 8

    def unavailable(*a):
        raise EngineUnavailableError("没装", "装它")

    _fake_store(monkeypatch, unavailable)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(cl.import_ics(file=_Upload(), context=_CTX))
    assert ei.value.status_code == 503
    assert ei.value.detail["install_hint"] == "装它"

    def bad_ics(*a):
        raise ValueError("坏ics")

    _fake_store(monkeypatch, bad_ics)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(cl.import_ics(file=_Upload(), context=_CTX))
    assert ei.value.status_code == 422

    monkeypatch.setattr(
        cl, "sync_caldav",
        lambda *a: (_ for _ in ()).throw(RuntimeError("down")))
    with pytest.raises(HTTPException) as ei:
        asyncio.run(cl.caldav_sync(body=_BODY, context=_CTX))
    assert ei.value.status_code == 502
    _drain()
