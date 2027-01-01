"""I/J v38: files/tus async upload blocking isolation.

upload_file and tus_patch are async (await body read) but ran
route/membership reads, upload scan, atomic write/fsync and the
tus per-upload threading lock synchronously on the gateway loop
(probe heartbeat gaps 1.02s / 1.26s).  Sync phases now run via
files._run_file_blocking: bounded admission shared by both
faces, busy fails fast 503 retryable, slot released only when
the worker thread truly ends.
"""
import asyncio
import threading
import time
import types

import pytest
from fastapi import HTTPException

from src.gateway import files as fm
from src.gateway import tus_uploads as tus


async def _heartbeat_gaps(coro):
    gaps = []
    last = time.monotonic()

    async def hb():
        nonlocal last
        for _ in range(100):
            await asyncio.sleep(0.02)
            now = time.monotonic()
            gaps.append(now - last)
            last = now

    task = asyncio.create_task(hb())
    try:
        result = await coro
    finally:
        await task
    return result, max(gaps)


class _Upload:
    filename = "probe.txt"

    def __init__(self):
        self.done = False

    async def read(self, n=-1):
        if self.done:
            return b""
        self.done = True
        return b"hello"

    async def close(self):
        pass


def test_upload_slow_scan_does_not_block_loop(monkeypatch, tmp_path):
    import src.security.upload_scan as us

    class _Scan:
        ok = True
        findings = []

    monkeypatch.setattr(
        us, "scan_bytes",
        lambda c, n: (time.sleep(1.0), _Scan())[1])
    route = types.SimpleNamespace(
        physical_root=str(tmp_path), owner=None, mode="all",
        inner="", within_account=False, prefix="")
    monkeypatch.setattr(fm, "_route", lambda *a, **k: route)
    monkeypatch.setattr(fm, "_assert_route_writable", lambda *a, **k: None)
    monkeypatch.setattr(fm, "_assert_safe_new_dir_path", lambda *a, **k: None)
    monkeypatch.setattr(
        fm, "_assert_not_internal_root_write", lambda *a, **k: None)
    monkeypatch.setattr(
        fm, "_resolve", lambda *a, **k: str(tmp_path / "probe.txt"))
    monkeypatch.setattr(fm, "_scope_block", lambda *a, **k: {})
    ctx = types.SimpleNamespace(principal="admin")
    result, gap = asyncio.run(_heartbeat_gaps(fm.upload_file(
        file=_Upload(), path="", account=None, context=ctx,
        idempotency_key=None)))
    assert result.status_code == 201
    assert (tmp_path / "probe.txt").read_bytes() == b"hello"
    assert gap < 0.5


def test_tus_patch_contended_lock_does_not_block_loop():
    uid = "b" * 32
    lock = tus._lock_for(uid)
    lock.acquire()
    threading.Timer(1.0, lock.release).start()
    req = types.SimpleNamespace(headers={
        "tus-resumable": "1.0.0",
        "content-type": "application/offset+octet-stream",
        "upload-offset": "0"})
    ctx = types.SimpleNamespace(principal="admin")

    async def scenario():
        with pytest.raises(HTTPException) as exc:
            await tus.tus_patch(uid, req, ctx)
        return exc.value.status_code

    status, gap = asyncio.run(_heartbeat_gaps(scenario()))
    assert status == 404  # neutral, unchanged after lock frees
    assert gap < 0.5


def test_busy_fails_fast_503_retryable(monkeypatch):
    monkeypatch.setenv("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT", "1")

    async def scenario():
        task = asyncio.create_task(fm._run_file_blocking(
            lambda: (time.sleep(0.6), "done")[1]))
        await asyncio.sleep(0.1)
        with pytest.raises(HTTPException) as exc:
            await fm._run_file_blocking(lambda: "never")
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "file_write_busy"
        assert exc.value.detail["retryable"] is True
        assert await task == "done"

    asyncio.run(scenario())


def test_cancel_keeps_slot_until_thread_ends(monkeypatch):
    monkeypatch.setenv("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT", "1")
    calls = []

    async def scenario():
        def slow():
            calls.append(1)
            time.sleep(0.6)
            return "done"

        task = asyncio.create_task(fm._run_file_blocking(slow))
        await asyncio.sleep(0.1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        with pytest.raises(HTTPException) as exc:
            await fm._run_file_blocking(lambda: "never")
        assert exc.value.status_code == 503
        await asyncio.sleep(0.7)
        assert calls == [1]
        assert await fm._run_file_blocking(lambda: "ok") == "ok"

    asyncio.run(scenario())


def test_invalid_cap_falls_back(monkeypatch):
    monkeypatch.setenv("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT", "junk")
    assert fm._max_file_blocking_in_flight() == 8
    monkeypatch.setenv("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT", "9999")
    assert fm._max_file_blocking_in_flight() == 64


def test_both_async_faces_use_bounded_pool():
    import ast
    import pathlib
    for mod, name in ((fm, "upload_file"), (tus, "tus_patch")):
        src = pathlib.Path(mod.__file__).read_text()
        tree = ast.parse(src)
        seg = None
        for node in ast.walk(tree):
            if isinstance(node, ast.AsyncFunctionDef) \
                    and node.name == name:
                seg = ast.get_source_segment(src, node)
        assert seg is not None
        assert "_run_file_blocking" in seg
