"""I/J v65: briefing TTS synthesis thread admission cap.

Probe before fix: 20 owners starting a briefing broadcast spawned
20 bare synthesis threads, all admitted, zero rejection -- a hung
TTS engine accumulated abandoned threads without bound, and stop()
only flips status so repeated restarts bypassed any per-owner
replacement. Now JARVIS_BRIEFING_MAX_IN_FLIGHT (default 4, clamp
[1,64], garbage fallback) caps in-flight synthesis; full fails
fast briefing_busy retryable before building the briefing or
touching the existing broadcast; the slot is released only when
the synthesis thread truly ends.
"""
from __future__ import annotations

import threading
import time

import pytest

import src.tasks.briefing_speech as bs
from src.tasks.briefing_speech import (
    BriefingSpeechService,
    _briefing_max_in_flight,
)


class _Result:
    wav_bytes = b"wav"
    engine = "fake"


@pytest.fixture(autouse=True)
def _plain_text(monkeypatch):
    monkeypatch.setattr(bs, "speech_text", lambda raw: raw)
    monkeypatch.setattr(
        bs, "split_speech_chunks", lambda raw: [raw] if raw else [])


def _service(synth):
    return BriefingSpeechService(
        briefing_builder=lambda owner: "hello", synthesizer=synth)


def _wait_status(svc, owner, status, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if svc.status(owner)["status"] == status:
            return True
        time.sleep(0.02)
    return False


def test_cap_full_rejects_distinct_owners_without_synth(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "2")
    gate = threading.Event()
    entered = []

    def synth(text):
        entered.append(text)
        gate.wait(10)
        return _Result()

    svc = _service(synth)
    try:
        assert svc.start("a")["status"] == "preparing"
        assert svc.start("b")["status"] == "preparing"
        rejected = svc.start("c")
        assert rejected["status"] == "failed"
        assert rejected["code"] == "briefing_busy"
        assert rejected["retryable"] is True
        assert svc.status("c")["status"] == "idle"
        time.sleep(0.2)
        assert len(entered) == 2
    finally:
        gate.set()


def test_restart_busy_keeps_existing_broadcast(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "1")
    gate = threading.Event()
    svc = _service(lambda text: (gate.wait(10), _Result())[1])
    try:
        first = svc.start("a")
        rejected = svc.start("a")
        assert rejected["code"] == "briefing_busy"
        assert rejected["broadcast_id"] == first["broadcast_id"]
        # 旧播报未被先停后拒：仍是同一条 preparing。
        current = svc.status("a")
        assert current["broadcast_id"] == first["broadcast_id"]
        assert current["status"] == "preparing"
    finally:
        gate.set()
    assert _wait_status(svc, "a", "ready")


def test_slot_freed_when_synthesis_truly_ends(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "1")
    svc = _service(lambda text: _Result())
    assert svc.start("a")["status"] in ("preparing", "ready")
    assert _wait_status(svc, "a", "ready")
    # 线程结束放槽后新播报可准入（等放槽与 ready 同步完成）。
    deadline = time.time() + 5
    while time.time() < deadline:
        out = svc.start("b")
        if out["status"] != "failed":
            break
        time.sleep(0.02)
    assert out["status"] in ("preparing", "ready")
    assert _wait_status(svc, "b", "ready")


def test_stop_does_not_free_slot_while_engine_hung(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "1")
    gate = threading.Event()
    svc = _service(lambda text: (gate.wait(10), _Result())[1])
    try:
        svc.start("a")
        svc.stop("a")
        # stop 只置状态，挂死合成线程仍占槽：新播报仍被拒。
        assert svc.start("b")["code"] == "briefing_busy"
    finally:
        gate.set()
    deadline = time.time() + 5
    while time.time() < deadline:
        out = svc.start("b")
        if out["status"] != "failed":
            break
        time.sleep(0.02)
    assert out["status"] in ("preparing", "ready")


def test_empty_briefing_releases_slot(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "1")
    svc = BriefingSpeechService(
        briefing_builder=lambda owner: "",
        synthesizer=lambda text: _Result())
    assert svc.start("a")["status"] == "failed"
    svc._briefing_builder = lambda owner: "hello"
    assert svc.start("a")["status"] in ("preparing", "ready")


def test_thread_start_failure_marks_failed_and_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "1")
    svc = _service(lambda text: _Result())

    class _BoomThread:
        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            raise RuntimeError("cannot start thread")

    real_thread = bs.threading.Thread
    monkeypatch.setattr(bs.threading, "Thread", _BoomThread)
    out = svc.start("a")
    assert out["status"] == "failed"
    monkeypatch.setattr(bs.threading, "Thread", real_thread)
    # 槽已释放：恢复真线程后可再准入，不留永久 preparing 占槽。
    assert svc.start("b")["status"] in ("preparing", "ready")


def test_env_clamp_and_garbage_fallback(monkeypatch):
    monkeypatch.delenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", raising=False)
    assert _briefing_max_in_flight() == 4
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "garbage")
    assert _briefing_max_in_flight() == 4
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "0")
    assert _briefing_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_BRIEFING_MAX_IN_FLIGHT", "9999")
    assert _briefing_max_in_flight() == 64
