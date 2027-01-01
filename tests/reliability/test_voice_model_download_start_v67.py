"""I/J v67: voice model download thread-start failure must not fake-download.

Probe (pre-fix): all three voice downloaders (wake small / wake KWS /
voiceprint, plus the same-pattern local-embedding downloader) set
running=True before Thread.start(); when start raised (can't start new
thread) running stayed True with empty error forever and every retry was
refused as "already downloading" -- a permanent fake download. The
download bodies also created the target dir before their try block, so a
mkdir failure killed the thread with running stuck True.
"""
from __future__ import annotations

import threading
from types import SimpleNamespace
from unittest import mock

import pytest

from src.knowledge import local_embedding
from src.voice import voiceprint, wake


def _reset(state) -> None:
    with state.lock:
        state.running = False
        state.done = False
        state.downloaded = 0
        state.error = ""
        if hasattr(state, "file"):
            state.file = ""


def _boom_start(self) -> None:
    raise RuntimeError("can't start new thread")


class _FakeThread:
    """Thread stand-in whose start succeeds without running the target."""

    def __init__(self, target=None, name=None, daemon=None):
        self.target = target

    def start(self) -> None:
        pass


_FACES = [
    ("wake_small", wake, "_DOWNLOAD", "start_small_model_download",
     {"small_model_path": lambda: SimpleNamespace(is_dir=lambda: False)}),
    ("wake_kws", wake, "_KWS_DOWNLOAD", "start_kws_model_download",
     {"kws_model_present": lambda: False}),
    ("voiceprint", voiceprint, "_DOWNLOAD", "start_model_download",
     {"model_path": lambda: SimpleNamespace(is_file=lambda: False)}),
    ("local_embedding", local_embedding, "_LOCAL_DOWNLOAD",
     "start_local_model_download", {"local_model_present": lambda: False}),
]


@pytest.mark.parametrize(
    ("name", "module", "state_attr", "start_attr", "present"), _FACES,
    ids=[f[0] for f in _FACES],
)
def test_thread_start_failure_rolls_back_and_retry_works(
        name, module, state_attr, start_attr, present):
    state = getattr(module, state_attr)
    start = getattr(module, start_attr)
    _reset(state)
    try:
        with mock.patch.multiple(module, **present), \
                mock.patch.object(threading.Thread, "start", _boom_start):
            result = start()
        assert result["started"] is False
        assert result["done"] is False
        assert "can't start new thread" in (
            result.get("error") or result.get("note") or "")
        assert state.running is False
        assert "can't start new thread" in state.error
        # Retry is not refused as a fake in-progress download.
        with mock.patch.multiple(module, **present), \
                mock.patch.object(module.threading, "Thread", _FakeThread):
            retry = start()
        assert retry["started"] is True
    finally:
        _reset(state)


def test_download_body_mkdir_failure_records_error_not_stuck_running():
    state = wake._DOWNLOAD
    _reset(state)
    state.running = True
    bad_dir = mock.Mock()
    bad_dir.mkdir.side_effect = OSError("read-only data dir")
    bad_dir.__truediv__ = lambda self, other: mock.Mock()
    try:
        with mock.patch.object(wake, "wake_model_dir", return_value=bad_dir):
            wake._download_small_model()
        assert state.running is False
        assert "read-only data dir" in state.error
    finally:
        _reset(state)


def test_kws_body_mkdir_failure_records_error_not_stuck_running(tmp_path):
    state = wake._KWS_DOWNLOAD
    _reset(state)
    state.running = True
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    try:
        with mock.patch.object(
                wake, "wake_model_dir", return_value=blocker / "sub"):
            wake._download_kws_model()
        assert state.running is False
        assert state.error
    finally:
        _reset(state)
