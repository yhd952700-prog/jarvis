"""I/J v41: documents/media/OCR/multimodal engine admission bound.

The four async faces ran sync CPU engines (reportlab/openpyxl/
pptx, zxing, pypdfium2, RapidOCR, perception) via bare
asyncio.to_thread, so admission was unbounded (probe: 20
concurrent OCR recognizes all admitted, queued in the default
executor pinning up to 20MB image each, zero refusals; a hung
engine queued every later request behind it forever).  Engine
phases now share run_engine_blocking bounded pool
JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT: full fails fast 503
retryable per-face busy code before touching the engine, slot
released only when the worker thread truly ends.
"""
import asyncio
import threading
import time
import types

import pytest
from fastapi import HTTPException

from src.common.barcode_decode import BarcodeUnavailableError
from src.common.engines import EngineUnavailableError
from src.gateway import documents as doc
from src.gateway import engine_blocking as eb
from src.gateway import media_tools as mt
from src.gateway import multimodal as mm
from src.gateway import ocr


class _Upload:
    filename = "a.png"

    async def read(self, n=-1):
        return b"x" * 100


def _ocr_result():
    return types.SimpleNamespace(
        text="hi", lines=[], engine="e", privacy={})


def _drain():
    async def wait():
        for _ in range(200):
            if eb._ENGINE_BLOCKING_INFLIGHT == 0:
                return
            await asyncio.sleep(0.02)
        raise AssertionError("engine pool did not drain")

    asyncio.run(wait())


def test_slow_ocr_does_not_block_loop(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "8")
    monkeypatch.setattr(
        ocr, "ocr_image_bytes",
        lambda *a: (time.sleep(0.6), _ocr_result())[1])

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
        out = await ocr.ocr_recognize(file=_Upload())
        await task
        return out, max(gaps)

    out, gap = asyncio.run(main())
    assert out["text"] == "hi"
    assert gap < 0.3
    _drain()


def test_full_pool_shared_across_faces_fails_fast(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    touched = []

    def slow_ocr(*a):
        touched.append("ocr")
        started.set()
        release.wait(5)
        return _ocr_result()

    monkeypatch.setattr(ocr, "ocr_image_bytes", slow_ocr)
    monkeypatch.setattr(mt, "_gate", lambda *a: "")
    monkeypatch.setattr(
        mt, "decode_barcodes",
        lambda data: touched.append("media") or [])
    monkeypatch.setattr(
        mm, "perceive_many",
        lambda items: touched.append("mm") or {})

    async def main():
        first = asyncio.create_task(ocr.ocr_recognize(file=_Upload()))
        assert await asyncio.to_thread(started.wait, 5)
        attempts = [
            (doc._generate(lambda: touched.append("doc") or b""),
             "documents_busy"),
            (mt.barcode_decode(None, file=_Upload(), space_id=None),
             "media_busy"),
            (mm.multimodal_perceive(
                files=[_Upload()], modalities=["image"], note=""),
             "multimodal_busy"),
            (ocr.ocr_recognize(file=_Upload()), "ocr_busy"),
        ]
        for coro, code in attempts:
            t0 = time.monotonic()
            with pytest.raises(HTTPException) as ei:
                await coro
            assert time.monotonic() - t0 < 0.5
            assert ei.value.status_code == 503
            assert ei.value.detail["code"] == code
            assert ei.value.detail["retryable"] is True
        assert touched == ["ocr"]
        release.set()
        assert (await first)["text"] == "hi"

    asyncio.run(main())
    _drain()


def test_twenty_concurrent_admit_cap_refuse_rest(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "8")
    release = threading.Event()
    calls = []

    def slow_ocr(*a):
        calls.append(1)
        release.wait(5)
        return _ocr_result()

    monkeypatch.setattr(ocr, "ocr_image_bytes", slow_ocr)

    async def main():
        tasks = [asyncio.create_task(ocr.ocr_recognize(file=_Upload()))
                 for _ in range(20)]
        await asyncio.sleep(0.5)
        refused = [t for t in tasks if t.done()]
        assert len(refused) == 12
        for t in refused:
            with pytest.raises(HTTPException) as ei:
                await t
            assert ei.value.detail["code"] == "ocr_busy"
        release.set()
        out = await asyncio.gather(
            *[t for t in tasks if t not in refused])
        assert len(out) == 8
        assert len(calls) == 8

    asyncio.run(main())
    _drain()


def test_cancel_does_not_free_slot_or_double_run(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "1")
    started = threading.Event()
    release = threading.Event()
    calls = []

    def slow_ocr(*a):
        calls.append(1)
        started.set()
        release.wait(5)
        return _ocr_result()

    monkeypatch.setattr(ocr, "ocr_image_bytes", slow_ocr)

    async def main():
        first = asyncio.create_task(ocr.ocr_recognize(file=_Upload()))
        assert await asyncio.to_thread(started.wait, 5)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        with pytest.raises(HTTPException) as ei:
            await ocr.ocr_recognize(file=_Upload())
        assert ei.value.detail["code"] == "ocr_busy"
        release.set()
        for _ in range(100):
            if eb._ENGINE_BLOCKING_INFLIGHT == 0:
                break
            await asyncio.sleep(0.02)
        assert eb._ENGINE_BLOCKING_INFLIGHT == 0
        assert len(calls) == 1
        out = await ocr.ocr_recognize(file=_Upload())
        assert out["text"] == "hi"
        assert len(calls) == 2

    asyncio.run(main())
    _drain()


def test_cap_env_invalid_and_clamped(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "junk")
    assert eb._max_engine_blocking_in_flight() == 8
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "0")
    assert eb._max_engine_blocking_in_flight() == 1
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "9999")
    assert eb._max_engine_blocking_in_flight() == 64
    monkeypatch.delenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT")
    assert eb._max_engine_blocking_in_flight() == 8


def test_engine_error_mapping_unchanged(monkeypatch):
    monkeypatch.setenv("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT", "8")

    def unavailable(*a):
        raise EngineUnavailableError("没装", "装它")

    monkeypatch.setattr(ocr, "ocr_image_bytes", unavailable)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(ocr.ocr_recognize(file=_Upload()))
    assert ei.value.status_code == 503
    assert ei.value.detail["install_hint"] == "装它"

    def bad(*a):
        raise ValueError("坏图")

    monkeypatch.setattr(ocr, "ocr_image_bytes", bad)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(ocr.ocr_recognize(file=_Upload()))
    assert ei.value.status_code == 400

    def bad_doc():
        raise ValueError("坏文档")

    with pytest.raises(HTTPException) as ei:
        asyncio.run(doc._generate(bad_doc))
    assert ei.value.status_code == 400

    monkeypatch.setattr(mt, "_gate", lambda *a: "")

    def no_barcode(data):
        raise BarcodeUnavailableError("没装条码")

    monkeypatch.setattr(mt, "decode_barcodes", no_barcode)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(mt.barcode_decode(None, file=_Upload(),
                                       space_id=None))
    assert ei.value.status_code == 503

    def bad_mm(items):
        raise ValueError("坏模态")

    monkeypatch.setattr(mm, "perceive_many", bad_mm)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(mm.multimodal_perceive(
            files=[_Upload()], modalities=["image"], note=""))
    assert ei.value.status_code == 400
    _drain()
