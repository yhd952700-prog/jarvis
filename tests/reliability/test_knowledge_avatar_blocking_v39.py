"""I/J v39: knowledge/avatar async upload blocking isolation.

AST scan of remaining async faces: enterprise upload_document ran
sink.write + service.ingest_file (extract/embed/DB) sync on the
loop, knowledge _stream_upload_to_temp ran sink.write sync, and
upload_bot_avatar ran atomic write/fsync + glob/unlink + DB sync
(probe heartbeat gaps 1.02s enterprise, 1.02s avatar).  Sync
phases now run via files._run_file_blocking shared bounded pool
(v38): busy fails fast 503 retryable, cancel defers temp cleanup
until the worker thread truly ends so ingest runs exactly once.
"""
import asyncio
import importlib
import pathlib
import time
import types

import pytest
from fastapi import HTTPException

from src.api.routes import knowledge as kr
from src.gateway import knowledge_enterprise as ke
from src.gateway import workbench as wb

importlib.import_module("src.gateway.files")  # warm lazy import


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
    filename = "a.txt"

    def __init__(self, data=b"hello"):
        self._data = data
        self.done = False

    async def read(self, n=-1):
        if self.done:
            return b""
        self.done = True
        return self._data

    async def close(self):
        pass


def _enterprise(monkeypatch, tmp_path, ingest):
    monkeypatch.setattr(ke, "knowledge_files_dir", lambda: tmp_path)
    monkeypatch.setattr(ke, "_with_body_space", lambda *a: a[1])
    monkeypatch.setattr(ke.service, "ingest_file", ingest)
    return ke.upload_document(
        request=None, file=_Upload(), title="", category_id="",
        doc_key="", visibility="", project_id="", source_ref="",
        description="", expires_at="", expiry_notice_days=30,
        tags="", note="", allow_low_quality=False, space_id=None,
        viewer=object())


def test_enterprise_slow_ingest_does_not_block_loop(
        monkeypatch, tmp_path):
    seen = {}

    def ingest(viewer, source=None, **kw):
        seen["body"] = pathlib.Path(source).read_bytes()
        time.sleep(1.0)
        return {"ok": True}

    result, gap = asyncio.run(_heartbeat_gaps(
        _enterprise(monkeypatch, tmp_path, ingest)))
    assert result == {"ok": True}
    assert seen["body"] == b"hello"
    assert gap < 0.5
    assert list((tmp_path / "_incoming").iterdir()) == []


def test_avatar_slow_write_does_not_block_loop(monkeypatch, tmp_path):
    import src.common.atomic_write as aw

    store = types.SimpleNamespace(
        avatar_dir=lambda: tmp_path,
        set_bot_avatar=lambda *a: {"id": "b1"})
    monkeypatch.setattr(wb, "get_workbench_store", lambda: store)
    monkeypatch.setattr(
        wb, "_visible_bot_or_404", lambda *a: {"id": "b1"})
    monkeypatch.setattr(wb, "validate_avatar_bytes", lambda c: "png")
    monkeypatch.setattr(
        aw, "atomic_write_bytes",
        lambda p, c: (time.sleep(1.0),
                      pathlib.Path(p).write_bytes(c))[1])
    ctx = types.SimpleNamespace(subtree=None, principal="admin")
    result, gap = asyncio.run(_heartbeat_gaps(wb.upload_bot_avatar(
        bot_id="b1", file=_Upload(b"\x89PNG"), space_id=None,
        context=ctx)))
    assert result == {"bot": {"id": "b1"}}
    assert gap < 0.5
    assert list(tmp_path.glob("*.png"))


def test_knowledge_stream_slow_write_does_not_block_loop(
        monkeypatch):
    real_open = pathlib.Path.open

    class SlowSink:
        def __init__(self, raw):
            self._raw = raw

        def write(self, chunk):
            time.sleep(1.0)
            return self._raw.write(chunk)

        def close(self):
            self._raw.close()

    monkeypatch.setattr(
        pathlib.Path, "open",
        lambda self, *a, **k: SlowSink(real_open(self, *a, **k))
        if (a and a[0] == "wb") or k.get("mode") == "wb"
        else real_open(self, *a, **k))

    async def scenario():
        path = await kr._stream_upload_to_temp(_Upload(), 1024)
        try:
            return path.read_bytes()
        finally:
            kr._cleanup_temp_upload(path)

    body, gap = asyncio.run(_heartbeat_gaps(scenario()))
    assert body == b"hello"
    assert gap < 0.5


def test_enterprise_cancel_ingest_once_and_temp_cleaned(
        monkeypatch, tmp_path):
    calls = []

    def ingest(viewer, source=None, **kw):
        time.sleep(0.6)
        calls.append(pathlib.Path(source).read_bytes())
        return {"ok": True}

    async def scenario():
        task = asyncio.create_task(
            _enterprise(monkeypatch, tmp_path, ingest))
        await asyncio.sleep(0.2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        for _ in range(60):
            if calls:
                break
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.2)

    asyncio.run(scenario())
    assert calls == [b"hello"]
    assert list((tmp_path / "_incoming").iterdir()) == []


def test_knowledge_oversize_still_cleans_temp(monkeypatch):
    before = set(pathlib.Path("/tmp").glob(
        kr._TEMP_UPLOAD_PREFIX + "*"))

    async def scenario():
        with pytest.raises(kr.FileTooLarge):
            await kr._stream_upload_to_temp(_Upload(b"x" * 10), 5)

    asyncio.run(scenario())
    after = set(pathlib.Path("/tmp").glob(
        kr._TEMP_UPLOAD_PREFIX + "*"))
    assert after <= before


def test_avatar_busy_fails_fast_before_disk(monkeypatch, tmp_path):
    from src.gateway import files as fm

    monkeypatch.setenv("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT", "1")
    store = types.SimpleNamespace(
        avatar_dir=lambda: tmp_path,
        set_bot_avatar=lambda *a: {"id": "b1"})
    monkeypatch.setattr(wb, "get_workbench_store", lambda: store)
    monkeypatch.setattr(
        wb, "_visible_bot_or_404", lambda *a: {"id": "b1"})
    ctx = types.SimpleNamespace(subtree=None, principal="admin")

    async def scenario():
        task = asyncio.create_task(fm._run_file_blocking(
            lambda: (time.sleep(0.6), "done")[1]))
        await asyncio.sleep(0.1)
        with pytest.raises(HTTPException) as exc:
            await wb.upload_bot_avatar(
                bot_id="b1", file=_Upload(b"\x89PNG"),
                space_id=None, context=ctx)
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "file_write_busy"
        assert exc.value.detail["retryable"] is True
        await task

    asyncio.run(scenario())
    assert list(tmp_path.iterdir()) == []
