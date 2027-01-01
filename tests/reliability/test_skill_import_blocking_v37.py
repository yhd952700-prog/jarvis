"""I/J v37: async skill upload endpoints blocking isolation.

inspect/import/share-import/upgrade are async (await upload read)
but ran package parse, signature verify, stage/install and the
TS-core limit lookup synchronously on the gateway loop, so one
slow package stalled every other request.  Sync work now runs
via _run_skill_blocking: bounded admission, busy fails fast 503
retryable, slot released only when the worker thread truly ends.
"""
import asyncio
import time

import pytest
from fastapi import HTTPException

from src.gateway import skills


class _Upload:
    def __init__(self, filename="x.md", raw=b"# hi\n"):
        self.filename = filename
        self._raw = raw

    async def read(self, n=-1):
        return self._raw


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


def test_import_slow_install_does_not_block_loop(monkeypatch):
    monkeypatch.setattr(
        skills, "_reject_share_package_via_plain_path", lambda raw: None)
    monkeypatch.setattr(
        skills, "stage_upload",
        lambda filename, raw: _Stage())
    monkeypatch.setattr(
        skills, "parse_upload",
        lambda name, text: _Spec())
    monkeypatch.setattr(
        skills, "_install_parsed",
        lambda *a, **k: (time.sleep(1.0), {"ok": True})[1])
    result, gap = asyncio.run(_heartbeat_gaps(
        skills.import_skill(
            file=_Upload(), confirm_permissions=False,
            principal="admin")))
    assert result == {"ok": True}
    assert gap < 0.5


class _Stage:
    manifest_name = "SKILL.md"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read_text(self):
        return "# hi\n"


class _Spec:
    runtime = {}


def test_inspect_slow_parse_does_not_block_loop(monkeypatch):
    monkeypatch.setattr(
        skills, "_inspect_skill_upload",
        lambda filename, raw: (time.sleep(1.0), {"ok": True})[1])
    result, gap = asyncio.run(_heartbeat_gaps(
        skills.inspect_skill(file=_Upload(), principal="admin")))
    assert result == {"ok": True}
    assert gap < 0.5


def test_busy_fails_fast_503_retryable(monkeypatch):
    monkeypatch.setenv("JARVIS_SKILL_MAX_BLOCKING_IN_FLIGHT", "1")
    async def scenario():
        async def occupy():
            def slow():
                time.sleep(0.6)
                return "done"
            return await skills._run_skill_blocking(slow)

        task = asyncio.create_task(occupy())
        await asyncio.sleep(0.1)
        with pytest.raises(HTTPException) as exc:
            await skills._run_skill_blocking(lambda: "never")
        assert exc.value.status_code == 503
        assert exc.value.detail["code"] == "skill_import_busy"
        assert exc.value.detail["retryable"] is True
        assert await task == "done"

    asyncio.run(scenario())


def test_cancel_keeps_slot_until_thread_ends(monkeypatch):
    monkeypatch.setenv("JARVIS_SKILL_MAX_BLOCKING_IN_FLIGHT", "1")
    calls = []

    async def scenario():
        def slow():
            calls.append(1)
            time.sleep(0.6)
            return "done"

        task = asyncio.create_task(skills._run_skill_blocking(slow))
        await asyncio.sleep(0.1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        # Slot still held: worker thread is still running.
        with pytest.raises(HTTPException) as exc:
            await skills._run_skill_blocking(lambda: "never")
        assert exc.value.status_code == 503
        await asyncio.sleep(0.7)
        assert calls == [1]
        assert await skills._run_skill_blocking(lambda: "ok") == "ok"

    asyncio.run(scenario())


def test_invalid_cap_falls_back(monkeypatch):
    monkeypatch.setenv("JARVIS_SKILL_MAX_BLOCKING_IN_FLIGHT", "junk")
    assert skills._max_skill_blocking_in_flight() == 8
    monkeypatch.setenv("JARVIS_SKILL_MAX_BLOCKING_IN_FLIGHT", "9999")
    assert skills._max_skill_blocking_in_flight() == 64


def test_all_four_async_endpoints_use_bounded_pool():
    import ast
    import pathlib
    src = pathlib.Path(skills.__file__).read_text()
    tree = ast.parse(src)
    wanted = {"inspect_skill", "import_share_package",
              "import_skill", "upgrade_skill"}
    seen = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) \
                and node.name in wanted:
            seg = ast.get_source_segment(src, node)
            seen[node.name] = "_run_skill_blocking" in seg
    assert seen == dict.fromkeys(wanted, True)
