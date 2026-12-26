"""Timeout/cancellation sweep: caller cancellation must not be swallowed,
and subprocess.run calls must carry a timeout."""
import asyncio
import subprocess
from pathlib import Path

import pytest

from src.ai.resident_pump import ResidentPump
from src.tasks.scheduler_host import HostedLocalScheduler


async def _stubborn():
    try:
        await asyncio.sleep(60)
    except asyncio.CancelledError:
        await asyncio.sleep(60)


def test_resident_stop_propagates_caller_cancellation():
    async def main():
        pump = ResidentPump(queue=object())
        pump._task = asyncio.create_task(_stubborn())
        await asyncio.sleep(0.05)
        stop = asyncio.create_task(pump.stop())
        await asyncio.sleep(0.05)
        stop.cancel()
        with pytest.raises(asyncio.CancelledError):
            await stop
        pump._task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pump._task

    asyncio.run(main())


def test_resident_stop_normal_still_swallows_inner_cancel():
    async def main():
        pump = ResidentPump(queue=object())
        pump._task = asyncio.create_task(asyncio.sleep(60))
        await asyncio.sleep(0.05)
        await pump.stop()  # inner cancelled by stop(): no raise
        assert pump._task.done()

    asyncio.run(main())


def test_resident_wait_stopped_propagates_caller_cancellation():
    async def main():
        pump = ResidentPump(queue=object())
        pump._task = asyncio.create_task(asyncio.sleep(60))
        await asyncio.sleep(0.05)
        waiter = asyncio.create_task(pump.wait_stopped(timeout=60))
        await asyncio.sleep(0.05)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert not pump._task.done()  # shield: waiter cancel must not kill pump
        pump._task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pump._task

    asyncio.run(main())


def test_scheduler_host_stop_propagates_caller_cancellation_and_cleans_up():
    events = []

    class FakeScheduler:
        def stop(self):
            events.append("stop")

        def close(self):
            events.append("close")

    async def main():
        host = HostedLocalScheduler(
            root="/tmp", scheduler=FakeScheduler(), stop_timeout=60)
        stubborn = asyncio.create_task(_stubborn())
        host._task = stubborn
        await asyncio.sleep(0.05)
        stop = asyncio.create_task(host.stop())
        await asyncio.sleep(0.05)
        stop.cancel()
        with pytest.raises(asyncio.CancelledError):
            await stop
        assert events == ["stop", "close"]  # cleanup still ran
        stubborn.cancel()
        with pytest.raises(asyncio.CancelledError):
            await stubborn

    asyncio.run(main())


def _capture_run(monkeypatch, module):
    calls = []

    def fake_run(args, **kwargs):
        calls.append(kwargs)
        return subprocess.CompletedProcess(args, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    return calls


def test_selfupgrade_git_and_cleanup_have_timeout(monkeypatch, tmp_path):
    from src.selfupgrade import manifest, staging

    calls = _capture_run(monkeypatch, manifest)
    manifest._git(Path("/tmp"), "status")
    assert calls and calls[-1].get("timeout")

    calls = _capture_run(monkeypatch, staging)
    staging.cleanup_staging(Path("/tmp"), tmp_path / "gone")
    assert calls and calls[-1].get("timeout")


def test_openssl_verify_has_timeout(monkeypatch):
    from src.kernels.audit import trusted_timestamp as tt

    calls = _capture_run(monkeypatch, tt)
    monkeypatch.setattr(tt, "_openssl", lambda: "openssl")
    ok, _reason = tt._verify_via_openssl(b"tok", b"data", b"ca", None)
    assert calls and calls[-1].get("timeout")
