"""I/J v72: Windows hotkey registrar single-instance.

Probe-measured before the fix: 10 concurrent register() calls with
different combos all returned True, the backend registered the same
hotkey id 10 times (peak 10), and unregister() killed only the
latest loop leaving 9 leaked; unregister() while peek() hung cleared
the handle so a fresh register ran a second loop beside the hung old
one (peak 2). Root cause: check-then-act spawn with no lifecycle
lock, and stop clearing the handle before true exit.
"""
import threading
import time

from src.automation import hotkey_windows as h


def _wait(pred, timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


class Backend:
    def __init__(self):
        self.reg = 0
        self.unreg = 0
        self.cur = 0
        self.peak = 0
        self.lock = threading.Lock()
        self.gate = threading.Event()
        self.gate.set()
        self.fail_register = False

    def register(self, *args):
        if self.fail_register:
            raise RuntimeError("hotkey occupied")
        with self.lock:
            self.reg += 1
            self.cur += 1
            self.peak = max(self.peak, self.cur)

    def unregister(self, *args):
        with self.lock:
            self.unreg += 1
            self.cur -= 1

    def peek(self):
        self.gate.wait(5)
        time.sleep(0.01)
        return None


def test_concurrent_different_combos_single_loop(monkeypatch):
    orig = h.parse_combo

    def slow(combo):
        time.sleep(0.05)
        return orig(combo)

    monkeypatch.setattr(h, "parse_combo", slow)
    backend = Backend()
    registrar = h.WindowsHotkeyRegistrar(backend=backend, ready_timeout=3)
    results = []
    threads = [
        threading.Thread(
            target=lambda i=i: results.append(
                registrar.register(("ctrl", "alt", chr(97 + i)))))
        for i in range(10)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    try:
        assert results.count(True) == 1
        assert backend.reg == 1
        assert backend.peak == 1
    finally:
        registrar.unregister()
    assert _wait(lambda: backend.cur == 0)


def test_concurrent_same_combo_idempotent():
    backend = Backend()
    registrar = h.WindowsHotkeyRegistrar(backend=backend, ready_timeout=3)
    results = []
    threads = [
        threading.Thread(
            target=lambda: results.append(
                registrar.register(("ctrl", "alt", "j"))))
        for _ in range(10)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    try:
        assert results.count(True) == 10
        assert backend.reg == 1
        assert backend.peak == 1
    finally:
        registrar.unregister()
    assert _wait(lambda: backend.cur == 0)


def test_unregister_hung_peek_refuses_second_loop():
    backend = Backend()
    registrar = h.WindowsHotkeyRegistrar(backend=backend, ready_timeout=0.2)
    assert registrar.register(("ctrl", "alt", "j")) is True
    backend.gate.clear()
    time.sleep(0.1)  # loop now hung inside peek
    registrar.unregister()  # join times out, old loop still alive
    assert registrar.registered is True  # truth retained, not fake-clear
    assert registrar.register(("ctrl", "alt", "k")) is False
    assert registrar.last_error == "hotkey_unregister_in_progress"
    assert backend.reg == 1
    assert backend.peak == 1
    backend.gate.set()
    assert _wait(lambda: not registrar.registered)
    assert _wait(lambda: backend.cur == 0)
    try:
        assert registrar.register(("ctrl", "alt", "k")) is True
        assert backend.reg == 2
        assert backend.peak == 1
    finally:
        registrar.unregister()


def test_thread_start_failure_retryable(monkeypatch):
    backend = Backend()
    registrar = h.WindowsHotkeyRegistrar(backend=backend, ready_timeout=2)
    real_thread = threading.Thread
    attempts = {"n": 0}

    class FlakyThread(real_thread):
        def start(self):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise RuntimeError("can't start new thread")
            return super().start()

    monkeypatch.setattr(h.threading, "Thread", FlakyThread)
    assert registrar.register(("ctrl", "alt", "j")) is False
    assert "hotkey_thread_start_failed" in registrar.last_error
    assert registrar.registered is False
    assert backend.reg == 0
    try:
        assert registrar.register(("ctrl", "alt", "j")) is True
        assert backend.reg == 1
    finally:
        registrar.unregister()


def test_backend_register_failure_no_unregister_and_retry():
    backend = Backend()
    backend.fail_register = True
    registrar = h.WindowsHotkeyRegistrar(backend=backend, ready_timeout=2)
    assert registrar.register(("ctrl", "alt", "j")) is False
    assert "hotkey occupied" in registrar.last_error
    assert registrar.registered is False
    assert backend.unreg == 0  # never registered: nothing to release
    backend.fail_register = False
    try:
        assert registrar.register(("ctrl", "alt", "j")) is True
        assert backend.reg == 1
    finally:
        registrar.unregister()
    assert _wait(lambda: backend.cur == 0)


def test_callback_unregister_then_register_refused_until_exit():
    backend = Backend()
    outcomes = []
    registrar = None

    def on_trigger():
        registrar.unregister()
        outcomes.append(registrar.register(("ctrl", "alt", "k")))

    messages = [(0, h.WM_HOTKEY, h.DEFAULT_HOTKEY_ID, 0)]

    class MsgBackend(Backend):
        def peek(self):
            if messages:
                return messages.pop(0)
            time.sleep(0.01)
            return None

    backend = MsgBackend()
    registrar = h.WindowsHotkeyRegistrar(
        on_trigger=on_trigger, backend=backend, ready_timeout=2)
    assert registrar.register(("ctrl", "alt", "j")) is True
    assert _wait(lambda: outcomes == [False])
    assert backend.reg == 1  # no second loop beside the exiting one
    assert _wait(lambda: not registrar.registered)
    try:
        assert registrar.register(("ctrl", "alt", "k")) is True
        assert backend.peak == 1
    finally:
        registrar.unregister()
