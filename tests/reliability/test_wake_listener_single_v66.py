"""I/J v66: wake listener stop/start must never run two listeners.

Probe (pre-fix): a source hung inside next() made stop_listener()
join-time-out, clear the handle and return True; start_listener()
then cleared the shared stop event and spawned a second listener --
peak 2 active sources, both consuming audio / recording wakes.
"""
from __future__ import annotations

import threading
import time
from types import SimpleNamespace

import pytest

from src import avatar_state_adapters
from src.voice import wake


class _Stream:
    ready = False

    def accept_waveform(self, rate, chunk):
        self.ready = True


class _Spotter:
    def __init__(self, result=""):
        self._result = result

    def create_stream(self):
        return _Stream()

    def is_ready(self, stream):
        ready, stream.ready = stream.ready, False
        return ready

    def decode_stream(self, stream):
        pass

    def get_result(self, stream):
        return self._result

    def reset_stream(self, stream):
        pass


@pytest.fixture(autouse=True)
def listener_notices(monkeypatch):
    notices = []
    monkeypatch.setattr(
        avatar_state_adapters, "notify_listening_started",
        lambda bot: notices.append(("started", bot)))
    monkeypatch.setattr(
        avatar_state_adapters, "notify_listening_ended",
        lambda bot: notices.append(("ended", bot)))
    monkeypatch.setattr(wake, "_get_spotter", lambda: _Spotter())
    yield notices
    # Teardown: release anything hung, then reset module state.
    with wake._LISTENER_LOCK:
        thread = wake._LISTENER_THREAD
        wake._LISTENER_STOP.set()
    if thread is not None:
        thread.join(timeout=3.0)
    with wake._LISTENER_LOCK:
        wake._LISTENER_THREAD = None
        wake._LISTENER_STOP = threading.Event()
        wake._LISTENER_STOPPING = False
        wake._LISTENER_ERROR = ""
        wake._WAKE_EVENTS.clear()


def _wait_dead(timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with wake._LISTENER_LOCK:
            thread = wake._LISTENER_THREAD
        if thread is None or not thread.is_alive():
            return True
        time.sleep(0.02)
    return False


def test_hung_source_stop_then_start_never_double_listens(listener_notices):
    release = threading.Event()
    entered = []

    def hung_source():
        entered.append("one")
        release.wait(10)
        yield [0.0] * 160

    assert wake.start_listener(audio_source=hung_source()) is True
    time.sleep(0.2)
    assert wake.is_listening() is True
    # Stop join times out (source hung): handle retained, not listening,
    # and a fresh start is refused instead of spawning listener #2.
    assert wake.stop_listener() is True
    assert wake.is_listening() is False
    assert wake.start_listener(audio_source=iter([])) is False
    assert entered == ["one"]
    assert "停止中" in wake._LISTENER_ERROR
    # Repeated stop does not re-notify.
    assert wake.stop_listener() is True
    assert listener_notices.count(("ended", "jarvis")) == 1
    # Once the old thread truly exits, start works again.
    release.set()
    assert _wait_dead()
    assert wake.start_listener(audio_source=iter([])) is True
    assert _wait_dead()
    assert wake.stop_listener() is True


def test_already_running_start_refused():
    release = threading.Event()

    def source():
        release.wait(10)
        yield [0.0] * 160

    assert wake.start_listener(audio_source=source()) is True
    time.sleep(0.1)
    assert wake.start_listener(audio_source=iter([])) is False
    release.set()
    assert wake.stop_listener() is True
    assert _wait_dead()


def test_stop_without_listener_is_false():
    assert wake.stop_listener() is False
    assert wake.is_listening() is False


def test_no_wake_recorded_after_stop(monkeypatch):
    monkeypatch.setattr(wake, "_get_spotter", lambda: _Spotter("贾维斯"))
    release = threading.Event()

    def source():
        release.wait(10)
        yield [0.0] * 160

    assert wake.start_listener(audio_source=source()) is True
    time.sleep(0.1)
    stopper = threading.Thread(target=wake.stop_listener)
    stopper.start()
    time.sleep(0.2)
    release.set()
    stopper.join(timeout=3.0)
    assert _wait_dead()
    assert wake._WAKE_EVENTS == []


def test_thread_start_failure_clears_handle(monkeypatch):
    class _BoomThread:
        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            raise RuntimeError("no threads")

        def is_alive(self):
            return False

    monkeypatch.setattr(
        wake, "threading",
        SimpleNamespace(Thread=_BoomThread, Event=threading.Event,
                        Lock=threading.Lock))
    assert wake.start_listener(audio_source=iter([])) is False
    assert wake._LISTENER_THREAD is None
    assert wake._LISTENER_ERROR == "RuntimeError"
    monkeypatch.undo()
    # Retry with the real threading module works.
    assert wake.start_listener(audio_source=iter([])) is True
    assert _wait_dead()
    assert wake.stop_listener() is True


def test_normal_restart_after_clean_stop():
    assert wake.start_listener(audio_source=iter([[0.0] * 160])) is True
    assert _wait_dead()
    assert wake.stop_listener() is True
    assert wake.start_listener(audio_source=iter([[0.0] * 160])) is True
    assert _wait_dead()
    assert wake.stop_listener() is True
    assert wake.is_listening() is False
