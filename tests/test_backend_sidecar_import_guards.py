"""sidecar 拉起重试移出导入期守卫（线3真后端，2026-12-29）。

JARVIS_LAZY_ROUTES 开时，首次 ensure 不在调用方线程同步重试拉起
sidecar（导入期堵门根因），改后台线程预热 + 调用方快速 fail-closed；
默认关行为不变（同步 ensure）。
"""
import threading
import time

import pytest

from src.dual_engine import computer


class _FakeSupervisor:
    def __init__(self):
        self.ever_started = False
        self.calls = 0
        self.started = threading.Event()

    def ensure_running(self, allow_start=True, cancel_event=None):
        self.calls += 1
        self.started.set()
        time.sleep(0.05)
        self.ever_started = True


def test_lazy_first_ensure_warms_in_background(monkeypatch):
    fake = _FakeSupervisor()
    monkeypatch.setenv("JARVIS_LAZY_ROUTES", "true")
    monkeypatch.setattr(computer, "default_supervisor", lambda: fake)
    monkeypatch.setattr(computer, "_raise_if_global_estop", lambda: None)
    monkeypatch.setattr(
        computer, "_raise_if_supervisor_reset", lambda s: None)
    t0 = time.time()
    with pytest.raises(computer.SidecarUnavailableError):
        computer.ensure_default_supervisor()
    assert time.time() - t0 < 0.04  # 不在调用方同步等拉起
    assert fake.started.wait(2)  # 后台预热真启动


def test_default_mode_ensure_stays_synchronous(monkeypatch):
    fake = _FakeSupervisor()
    monkeypatch.delenv("JARVIS_LAZY_ROUTES", raising=False)
    monkeypatch.setattr(computer, "default_supervisor", lambda: fake)
    monkeypatch.setattr(computer, "_raise_if_global_estop", lambda: None)
    monkeypatch.setattr(
        computer, "_raise_if_supervisor_reset", lambda s: None)
    monkeypatch.setattr(
        computer, "_raise_if_global_estop_after_start", lambda s: None)
    assert computer.ensure_default_supervisor() is fake
    assert fake.calls == 1
